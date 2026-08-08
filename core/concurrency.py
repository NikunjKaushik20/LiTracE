"""Thread-pool fan-out for independent, I/O-bound LLM/API calls.

These pipelines make many independent per-item calls (one extraction per
paper, one stance classification per citation, one comparison per candidate
contradiction pair). Running them serially is the dominant cost in wall-clock
time; since each call is I/O-bound (network), a thread pool gives a large
speedup with no added complexity for the caller.
"""
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, TypeVar

T = TypeVar("T")
R = TypeVar("R")


def parallel_map(fn: Callable[[T], R], items: list[T], max_workers: int = 8) -> list[R | None]:
    """Apply fn to each item concurrently. Failed items yield None instead of raising."""
    if not items:
        return []

    def _safe(item: T) -> R | None:
        try:
            return fn(item)
        except Exception:
            return None

    with ThreadPoolExecutor(max_workers=min(max_workers, len(items))) as pool:
        return list(pool.map(_safe, items))
