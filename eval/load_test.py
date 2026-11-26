from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any

import httpx

from production_rag.config import REPORT_DIR

DEFAULT_QUERY = "How does FastAPI dependency injection work?"


def _percentile(samples: list[float], percentile: int) -> float:
    ordered = sorted(samples)
    if not ordered:
        raise ValueError("percentile requires at least one sample")
    rank = max(1, math.ceil(percentile / 100 * len(ordered)))
    return round(ordered[rank - 1], 3)


def _summarize(samples: list[float]) -> dict[str, float | int]:
    return {
        "p50_ms": round(statistics.median(samples), 3),
        "p95_ms": _percentile(samples, 95),
        "count": len(samples),
    }


async def _request(
    client: httpx.AsyncClient,
    base_url: str,
    query: str,
    user_role: str,
) -> dict[str, Any]:
    start = perf_counter()
    response = await client.post(
        f"{base_url.rstrip('/')}/query",
        json={"question": query, "user_role": user_role},
    )
    response.raise_for_status()
    payload = response.json()
    elapsed_ms = (perf_counter() - start) * 1000
    trace = payload.get("trace")
    if not isinstance(trace, dict) or not isinstance(trace.get("stages_ms"), dict):
        raise ValueError("API response is missing trace.stages_ms")
    return {
        "e2e_ms": elapsed_ms,
        "stages_ms": trace["stages_ms"],
        "status": payload.get("answer", {}).get("status"),
    }


async def _run_phase(
    client: httpx.AsyncClient,
    base_url: str,
    query: str,
    user_role: str,
    count: int,
    workers: int,
) -> dict[str, Any]:
    semaphore = asyncio.Semaphore(workers)

    async def limited_request() -> dict[str, Any]:
        async with semaphore:
            return await _request(client, base_url, query, user_role)

    started = perf_counter()
    results = await asyncio.gather(*(limited_request() for _ in range(count)))
    elapsed_seconds = perf_counter() - started
    stage_values: dict[str, list[float]] = {}
    for result in results:
        for stage, value in result["stages_ms"].items():
            stage_values.setdefault(stage, []).append(float(value))
    return {
        "client_e2e": _summarize([result["e2e_ms"] for result in results]),
        "server_stages": {
            stage: _summarize(values)
            for stage, values in sorted(stage_values.items())
        },
        "elapsed_seconds": round(elapsed_seconds, 3),
        "throughput_requests_per_second": round(count / elapsed_seconds, 3),
        "answer_statuses": {
            status: sum(result["status"] == status for result in results)
            for status in sorted({result["status"] for result in results})
        },
    }


async def run_load_test(
    base_url: str,
    workers: int = 5,
    requests: int = 10,
    query: str = DEFAULT_QUERY,
    user_role: str = "public",
) -> dict[str, Any]:
    if not 1 <= workers <= 20:
        raise ValueError("workers must be between 1 and 20")
    if requests < workers:
        raise ValueError("requests must be at least the worker count")
    if user_role not in {"public", "staff"}:
        raise ValueError("user_role must be 'public' or 'staff'")
    if not query.strip():
        raise ValueError("query must not be blank")

    limits = httpx.Limits(
        max_connections=workers,
        max_keepalive_connections=workers,
    )
    async with httpx.AsyncClient(limits=limits, timeout=120) as client:
        cold = await _run_phase(client, base_url, query, user_role, 1, 1)
        repeated = await _run_phase(
            client,
            base_url,
            query,
            user_role,
            requests,
            workers,
        )
    return {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "workers": workers,
        "query": query,
        "user_role": user_role,
        "http_client": "one persistent httpx.AsyncClient for both phases",
        "cache_note": (
            "Repeated identical requests run after the cold request; the service "
            "has no response cache, so these measure warmed model, DB, and "
            "keep-alive connections rather than cached answers."
        ),
        "cold": cold,
        "repeated_warm": repeated,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Measure cold and repeated concurrent /query latency."
    )
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--requests", type=int, default=10)
    parser.add_argument("--query", default=DEFAULT_QUERY)
    parser.add_argument("--user-role", choices=("public", "staff"), default="public")
    parser.add_argument("--output", type=Path)
    arguments = parser.parse_args()
    report = asyncio.run(
        run_load_test(
            arguments.url,
            workers=arguments.workers,
            requests=arguments.requests,
            query=arguments.query,
            user_role=arguments.user_role,
        )
    )
    output = json.dumps(report, indent=2)
    if arguments.output is not None:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(output + "\n", encoding="utf-8")
        print(f"Load report: {arguments.output}")
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
