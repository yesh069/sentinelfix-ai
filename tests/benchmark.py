"""Read-only loopback benchmark."""

import statistics
import time
from concurrent.futures import ThreadPoolExecutor

import httpx


def read(_):
    start = time.perf_counter()
    response = client.get("/api/incidents")
    response.raise_for_status()
    return (time.perf_counter() - start) * 1000


with httpx.Client(
    base_url="http://127.0.0.1:8765", headers={"x-console": "1"}, trust_env=False
) as client:
    count = client.get("/api/incidents").json()["total"]
    with ThreadPoolExecutor(4) as pool:
        results = sorted(pool.map(read, range(60)))
    print(
        f"60 reads, 4 workers, {count} incidents, median {statistics.median(results):.1f} ms, p95 {results[56]:.1f} ms"
    )
