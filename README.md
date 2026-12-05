# Voice Agent Safety & Invariant Verification

Problem 4: an audit system that checks AI voice-agent calls against policy
rules at 100,000-call scale.

## Run (one command)

```
make run
```

Without `make`:

```
docker build -t yubi-voice-safety . && docker run --rm yubi-voice-safety
```

This generates 100,000 synthetic calls (with planted violations), checks them,
and prints throughput, per-rule precision/recall, and latency. It takes well
under 3 minutes.

## Run the tests

```
make test
```

Expected: `101 passed, 3 xfailed` (the 3 xfails are documented known limits).

## Architecture

```
Call -> [6 deterministic rules] -> engine verdict
                                      |
                  FAIL: kept as is    |   PASS/REVIEW + suspicious wording
                                      v
                              judge (mock LLM) -> can only escalate to FAIL
```

| File | Role |
|---|---|
| `src/models.py` | Immutable data models (Call, Verdict, Violation) |
| `src/policy.py` | Policy numbers (hours, max calls/day) in one place |
| `src/generator.py` | Seeded synthetic calls with an answer key |
| `src/rules/` | Six rules: hours, frequency, disclosure, privacy, abuse, promises |
| `src/engine.py` | Runs all rules, fail-safe verdicts |
| `src/judge.py` | Judge interface + offline mock for gray-area calls |
| `src/pipeline.py` | Parallel, ordered, completeness-checked processing |
| `src/metrics.py` | Precision/recall, throughput, latency percentiles |
| `tests/` | Unit, invariant (metamorphic), edge-case, known-limit tests |

## Options

```
python -m src.main --calls 20000 --workers 4 --seed 7
```