"""Read-only PR.social API monitor.

This worker checks service/API availability and writes a heartbeat to the
local database. It does not claim tasks, perform social actions, or submit reports.
"""
import os
import signal
import time

import database
from api import PRSocialAPI

INTERVAL = max(60, int(os.environ.get("MONITOR_INTERVAL", "300")))
running = True


def stop(_signum, _frame):
    global running
    running = False


def check_once(api):
    result = api.services()
    if result.get("error"):
        database.log_event("MONITOR_ERROR", result["error"])
        return False
    services = result.get("services", [])
    if not isinstance(services, list):
        database.log_event("MONITOR_ERROR", "Format daftar layanan API tidak valid.")
        return False
    database.log_event("MONITOR", f"API terhubung; {len(services)} layanan terdeteksi.")
    return True


def main():
    global running
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    api = PRSocialAPI()
    database.log_event("MONITOR", "Worker monitoring dimulai.")
    while running:
        check_once(api)
        for _ in range(INTERVAL):
            if not running:
                break
            time.sleep(1)
    database.log_event("MONITOR", "Worker monitoring dihentikan.")


if __name__ == "__main__":
    main()
