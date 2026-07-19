#!/usr/bin/env python3
"""
evaluate.py  -  Phase 6: measure the system against the proposal's success metrics.

Runs many automated trials in simulation and reports:
  1. Position accuracy   (target < 1 cm)      - IK round-trip error
  2. Collision rate      (target 0)           - collisions in planned paths
  3. Command success     (target > 98%)       - English command -> valid motion
  4. Task completion     (target > 95%)       - command -> reach target in tolerance
  5. Joint-angle accuracy(target > 95%)       - joints settling on target (sim servos)

    python scripts/evaluate.py

Everything runs in simulation with no hardware. Metrics that involve the
*physical* arm (real servo accuracy, real task completion) will be re-measured
once the ESP32/hardware is connected; this quantifies the twin + planner today.
"""
import numpy as np

import arm_lib as A
from nlp_command import interpret, NAMED_LOCATIONS

rng = np.random.default_rng(42)   # fixed seed -> reproducible numbers for the report
chain = A.load_arm()
OBSTACLES = [A.Box([0.33, 0.0, 0.11], [0.09, 0.11, 0.11])]
JOINT_LIMITS = [(-3.1416, 3.1416), (-2.0944, 2.0944), (-2.6180, 2.6180),
                (-3.1416, 3.1416), (-2.0944, 2.0944), (-3.1416, 3.1416)]
TOL_M = 0.01      # 1 cm position tolerance
TOL_DEG = 1.0     # joint tolerance


def random_config():
    return [float(rng.uniform(lo, hi)) for lo, hi in JOINT_LIMITS]


def random_reachable_target():
    """FK of a random valid config -> a target guaranteed to be reachable."""
    return tuple(A.tcp_position(chain, random_config()))


def metric_position_accuracy(n=500):
    errs = []
    for _ in range(n):
        tgt = random_reachable_target()
        _, _, err = A.solve_ik(chain, tgt)
        errs.append(err * 1000.0)   # mm
    e = np.array(errs)
    return {"n": n, "mean": e.mean(), "median": np.median(e),
            "p95": np.percentile(e, 95), "max": e.max(),
            "under_1cm_pct": 100.0 * np.mean(e < TOL_M * 1000)}


def metric_collision(n=300):
    planned = replanned = colliding = failed = 0
    for _ in range(n):
        s, g = random_reachable_target(), random_reachable_target()
        path, log = A.plan_safe(chain, s, g, OBSTACLES)
        if path is None:
            failed += 1
            continue
        planned += 1
        if len(log) > 1:
            replanned += 1
        if A.path_collisions(chain, path, OBSTACLES) > 0:
            colliding += 1
    return {"n": n, "planned": planned, "replanned": replanned,
            "failed": failed, "colliding": colliding}


COMMAND_BATTERY = [
    # named locations
    "move to the left bin", "go to the right bin", "return home",
    "go to the drop zone", "move to center",
    # explicit coordinates (reachable)
    "go to x 0.3 y 0.1 z 0.4", "go to x 0.35 y -0.2 z 0.3",
    "go to x 0.25 y 0.25 z 0.5", "go to x 0.4 y 0.0 z 0.3",
    "go to x 0.2 y -0.25 z 0.45",
    # directions
    "reach up high", "move down", "go forward", "come back",
    "move up and to the left", "move down and to the right",
    "shift left", "nudge right and up",
    # deliberate edge cases (should be safely refused)
    "go to x 0.48 y 0.38 z 0.85", "reach as far up and forward as possible",
]


def metric_commands():
    home = NAMED_LOCATIONS["home"]
    rows, reachable_ok, safe_ok, reached_ok = [], 0, 0, 0
    for cmd in COMMAND_BATTERY:
        r = interpret(cmd)
        tgt = (r["x"], r["y"], r["z"])
        _, _, err = A.solve_ik(chain, tgt)
        reachable = err < TOL_M
        safe = reached = False
        if reachable:
            path, _ = A.plan_safe(chain, home, tgt, OBSTACLES)
            if path is not None:
                safe = True
                final = A.tcp_position(chain, path[-1])
                reached = float(np.linalg.norm(final - np.array(tgt))) < TOL_M
        reachable_ok += reachable
        safe_ok += (reachable and safe)
        reached_ok += reached
        rows.append((cmd, reachable, safe, reached))
    n = len(COMMAND_BATTERY)
    return {"n": n, "rows": rows,
            "command_success_pct": 100.0 * safe_ok / n,
            "task_completion_pct": 100.0 * reached_ok / n}


def metric_joint_accuracy(n=60, max_step_deg=8.0):
    """Simulate slew-limited, noisy servos following planned motions; measure
    the final settled joint error vs the commanded target."""
    finals = []
    for _ in range(n):
        s, g = random_reachable_target(), random_reachable_target()
        path, _ = A.plan_safe(chain, s, g, OBSTACLES)
        if path is None:
            continue
        target_deg = np.degrees([float(a) for a in path[-1]])
        cur = np.degrees([float(a) for a in path[0]])
        # follow the streamed waypoints, then settle on the final target
        stream = [np.degrees([float(a) for a in q]) for q in path] + [target_deg] * 30
        for wp in stream:
            step = np.clip(wp - cur, -max_step_deg, max_step_deg)
            cur = cur + step + rng.normal(0, 0.05, size=6)  # servo noise
        finals.append(float(np.max(np.abs(cur - target_deg))))
    f = np.array(finals)
    return {"n": len(finals), "mean": f.mean(), "max": f.max(),
            "within_tol_pct": 100.0 * np.mean(f < TOL_DEG)}


def bar(ok):
    return "PASS" if ok else "below target"


def main():
    print("\n" + "=" * 64)
    print("  DIGITAL TWIN - SIMULATION EVALUATION")
    print("=" * 64)

    p = metric_position_accuracy()
    print(f"\n1. POSITION ACCURACY   (target < 1 cm)   [{p['n']} random targets]")
    print(f"   mean {p['mean']:.3f} mm | median {p['median']:.3f} mm | "
          f"95th {p['p95']:.3f} mm | max {p['max']:.3f} mm")
    print(f"   within 1 cm: {p['under_1cm_pct']:.1f}%   -> {bar(p['under_1cm_pct'] >= 99)}")

    c = metric_collision()
    rate = 100.0 * c["colliding"] / max(c["planned"], 1)
    print(f"\n2. COLLISION RATE      (target 0)        [{c['n']} random motions]")
    print(f"   planned {c['planned']} | needed replanning {c['replanned']} | "
          f"unreachable {c['failed']}")
    print(f"   paths with a collision: {c['colliding']}  ({rate:.2f}%)   "
          f"-> {bar(c['colliding'] == 0)}")

    cm = metric_commands()
    print(f"\n3. COMMAND SUCCESS     (target > 98%)    [{cm['n']} commands]")
    print(f"   success: {cm['command_success_pct']:.1f}%   "
          f"-> {bar(cm['command_success_pct'] >= 98)}")
    print(f"\n4. TASK COMPLETION     (target > 95%)    [{cm['n']} commands]")
    print(f"   completed: {cm['task_completion_pct']:.1f}%   "
          f"-> {bar(cm['task_completion_pct'] >= 95)}")
    print("   failures (correctly refused / unreachable):")
    for cmd, reach, safe, reached in cm["rows"]:
        if not (reach and safe and reached):
            why = "unreachable target" if not reach else "no safe path"
            print(f"     - \"{cmd}\"  ({why})")

    j = metric_joint_accuracy()
    print(f"\n5. JOINT-ANGLE ACCURACY (target > 95%)   [{j['n']} motions, sim servos]")
    print(f"   final joint error: mean {j['mean']:.3f} deg | max {j['max']:.3f} deg")
    print(f"   joints within {TOL_DEG:.0f} deg: {j['within_tol_pct']:.1f}%   "
          f"-> {bar(j['within_tol_pct'] >= 95)}")

    print("\n" + "=" * 64)
    print("  Note: simulation results. Physical-arm accuracy, real joint")
    print("  error, and true task completion will be re-measured with the")
    print("  ESP32/hardware connected (Phase 5b).")
    print("=" * 64 + "\n")


if __name__ == "__main__":
    main()
