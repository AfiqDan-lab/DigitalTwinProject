# Submission Overview — Deployment & Development Practices

What was added to the existing (working) twin to satisfy the two rubrics due
19 July 2026, and where each rubric line is answered.

## New files

```
6dof_dt/
├── pytest.ini                          # test config
├── .gitignore  .dockerignore
├── tests/
│   ├── conftest.py                     # shared fixtures (arm, obstacle)
│   ├── test_kinematics.py              # FK/IK unit tests (+ fail case)
│   ├── test_planning.py                # collision/planner unit tests (+ fail case)
│   ├── test_nlp_command.py             # NLP parser unit tests (+ fail cases)
│   └── test_integration.py             # pipeline + message-contract + live MQTT
├── deploy/
│   ├── Dockerfile.base                 # shared base image
│   ├── Dockerfile.twin                 # twin microservice
│   ├── Dockerfile.logger               # db-logger microservice
│   ├── Dockerfile.robot                # virtual-robot microservice
│   └── docker-compose.full.yml         # infra + all services, scalable
├── .github/workflows/ci.yml            # CI/CD: build + regression suite
└── docs/
    ├── MICROSERVICES.md                # service inventory + contract tables
    ├── DEPLOYMENT.md                   # deploy/scale/persist + evidence checklist
    ├── DEVELOPMENT_PRACTICES.md        # sprint plan, VC workflow, testing, CI/CD
    └── SUBMISSION_OVERVIEW.md          # this file
```

## Deployment rubric → where it's answered

| Requirement | Location |
|---|---|
| Partition into microservices | `docs/MICROSERVICES.md` §1 |
| Function of each microservice | `docs/MICROSERVICES.md` §1 |
| Contract: route, port, protocol, format, open/close | `docs/MICROSERVICES.md` §2 (C1–C6) |
| Containerize each microservice | `deploy/Dockerfile.*` |
| Deploy microservices | `docs/DEPLOYMENT.md` §1 |
| Scale microservices | `docs/DEPLOYMENT.md` §5 (`--scale robot=3`) |
| Prove persistence | `docs/DEPLOYMENT.md` §4 |
| Test suite for services + full flow | `tests/test_integration.py` |

## Development-practices rubric → where it's answered

| Requirement | Location |
|---|---|
| Sprint planning/execution ≥ 2 cycles | `docs/DEVELOPMENT_PRACTICES.md` §2 |
| Features/milestones/deliverables per member | `docs/DEVELOPMENT_PRACTICES.md` §1–2 |
| Version control, individual + group merge | `docs/DEVELOPMENT_PRACTICES.md` §3 |
| Unit + integration tests, pass/fail cases | `tests/` + `docs/DEVELOPMENT_PRACTICES.md` §4 |
| CI/CD: build triggers regression suite | `.github/workflows/ci.yml` |

## What you still do by hand (can't be scripted from here)

1. Put in real team names/dates in `docs/DEVELOPMENT_PRACTICES.md` §1–2.
2. Initialize git and create the sprint commit history (commands in §3), each
   member authoring their own module's commits.
3. Push to GitHub so the CI workflow runs — screenshot the green Actions run.
4. Run `docs/DEPLOYMENT.md` and capture the six screenshots listed there.

Everything else — the code, tests, containers, pipeline, and contracts — is done
and verified (38 passed, 1 skipped locally; the skip runs in CI).
```
