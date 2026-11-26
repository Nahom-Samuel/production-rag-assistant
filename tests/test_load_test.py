from eval.load_test import _summarize


def test_load_test_latency_summary_uses_p50_and_nearest_rank_p95() -> None:
    assert _summarize([1, 2, 3, 4, 5]) == {
        "p50_ms": 3,
        "p95_ms": 5,
        "count": 5,
    }
