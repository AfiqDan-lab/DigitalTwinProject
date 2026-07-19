#!/usr/bin/env python3
"""
check_stack.py  -  verify the Phase 0 Docker services are up and reachable.

Run this AFTER `docker compose up -d`. It uses only the Python standard
library, so you can run it before installing requirements.txt.

    python scripts/check_stack.py
"""
import socket
import sys
import urllib.request
import urllib.error

HOST = "localhost"


def port_open(host: str, port: int, timeout: float = 2.0) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        return s.connect_ex((host, port)) == 0


def http_ok(url: str, timeout: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return 200 <= r.status < 500  # any structured HTTP reply == service alive
    except urllib.error.HTTPError as e:
        return 200 <= e.code < 500        # e.g. 401 still means it's running
    except Exception:
        return False


def main() -> int:
    checks = [
        ("Mosquitto (MQTT 1883)", lambda: port_open(HOST, 1883)),
        ("InfluxDB (8086)",       lambda: http_ok(f"http://{HOST}:8086/health")),
        ("Grafana (3000)",        lambda: http_ok(f"http://{HOST}:3000/api/health")),
    ]

    print("Checking Phase 0 stack...\n")
    all_ok = True
    for name, check in checks:
        ok = check()
        all_ok &= ok
        print(f"  [{'OK ' if ok else 'DOWN'}]  {name}")

    print()
    if all_ok:
        print("All services are up. Open Grafana at http://localhost:3000 "
              "(admin / admin) and InfluxDB at http://localhost:8086.")
        return 0
    print("One or more services are down. Try:  docker compose ps   and   "
          "docker compose logs")
    return 1


if __name__ == "__main__":
    sys.exit(main())
