"""One explicit retry wave of environment failures, preserving all attempts."""

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .combine_archive import dump
from .combine_data import OUTPUT
from .combine_runner import infrastructure_failure, launch_job, progress, receipts


def candidates():
    latest = {(r["pair_id"], r["condition"]): r for r in receipts()}
    return [(key, r) for key, r in latest.items() if infrastructure_failure(r)]


def main():
    import msvcrt

    with (OUTPUT / "retry.lock").open("a+b") as lock:
        lock.write(b"0")
        lock.flush()
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        selected = candidates()
        plan = {
            "pid": os.getpid(),
            "started": time.time(),
            "status": "running",
            "concurrency": 5,
            "policy": "Only infrastructure failures; never max_turns or model finalize failures",
            "jobs": [
                {
                    "pair_id": key[0],
                    "condition": key[1],
                    "prior_record": r["record"],
                    "prior_error": r.get("error"),
                    "prior_stop_reason": r["stop_reason"],
                }
                for key, r in selected
            ],
        }
        dump(OUTPUT / "retry_batch.json", plan)
        print(
            json.dumps(
                {"retry_jobs": [key for key, _ in selected]}, ensure_ascii=False
            ),
            flush=True,
        )
        with ThreadPoolExecutor(max_workers=5) as pool:
            futures = [
                pool.submit(launch_job, key, retry_infrastructure=True)
                for key, _ in selected
            ]
            for future in as_completed(futures):
                future.result()
                progress()
        plan.update(status="completed", finished=time.time())
        dump(OUTPUT / "retry_batch.json", plan)
        progress()


if __name__ == "__main__":
    main()
