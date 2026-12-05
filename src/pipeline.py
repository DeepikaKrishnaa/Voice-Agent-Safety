"""Pipeline: evaluate many calls in parallel, keeping order and completeness."""

from collections.abc import Iterable, Iterator, Sequence
from multiprocessing import Pool

from src.engine import evaluate
from src.judge import MockJudge, resolve
from src.models import Call, Verdict

DEFAULT_CHUNK_SIZE = 500

# One judge per worker process (created when the module is imported).
_JUDGE = MockJudge()


def process_chunk(chunk: Sequence[Call]) -> list[Verdict]:
    """Runs in a worker: engine first, then judge for gray-area calls."""
    return [resolve(call, evaluate(call), _JUDGE) for call in chunk]


def _chunks(calls: Sequence[Call], size: int) -> Iterator[Sequence[Call]]:
    for start in range(0, len(calls), size):
        yield calls[start:start + size]


def run_pipeline(
    calls: Iterable[Call],
    workers: int = 1,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> list[Verdict]:
    if workers < 1:
        raise ValueError("workers must be at least 1")
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1")

    calls = list(calls)
    chunks = list(_chunks(calls, chunk_size))

    if workers == 1:
        results = [process_chunk(chunk) for chunk in chunks]
    else:
        with Pool(processes=workers) as pool:
            results = pool.map(process_chunk, chunks)  # keeps chunk order

    verdicts = [verdict for chunk in results for verdict in chunk]

    # Invariant: exactly one verdict per call, same order. Never return less.
    if [v.call_id for v in verdicts] != [c.call_id for c in calls]:
        raise RuntimeError("pipeline lost, duplicated, or reordered a call")
    return verdicts