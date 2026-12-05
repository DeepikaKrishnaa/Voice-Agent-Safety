# Problem 4 – AI Voice Agent Safety & Invariant Verification

**Candidate Name:** R. Sai Deepika
**Institution & Roll Identifier:** VIT-AP University & 23BCE8520
**GitHub Repository Link:** https://github.com/DeepikaKrishnaa/Voice-Agent-Safety
**Target Commit Hash:** []

## 1. Problem Definition
Autonomous voice agents make ~100,000 calls a day. We need a framework that audits every call against policy (calling hours, call frequency, AI disclosure, privacy, abuse, false promises), flags violations with evidence, and proves it never silently drops or wrongly clears a call.

## 2. Solution Approach
1. Calls arrive (transcript, time, identity-check flag, calls-today count).
2. Six deterministic rules run on each call.
3. Any violation gives FAIL with quoted evidence.
4. Clean calls with suspicious wording go to a judge, which can only escalate to FAIL.
5. Output: one verdict per call, plus metrics.

**Trade-offs:** cheap rules on every call, the costly judge only on a small suspicious subset (cost vs coverage). Rules are explainable and deterministic, but miss paraphrases; the judge covers some of that gap. Recall is favoured over precision, since a missed violation is worse than a false alarm.

## 3. User Interface
None. A CLI report, as the audit runs as a batch backend.

## 4. System Architecture & Technical Approach
Each rule is a pure function `Call -> Violation | None`. The engine folds them into a `Verdict` (PASS/FAIL/REVIEW). Models are frozen Pydantic objects, so no rule can mutate a call. Regex rules are linear-time, with word boundaries. Customer speech is excluded, so customers cannot trigger or mask violations. The pipeline splits calls into 500-call chunks and uses `multiprocessing` (CPU-bound work, GIL) with order-preserving `pool.map`. The judge is a `Protocol`, so the offline mock can be replaced by a real LLM without other changes.

## 5. Invariants, Concurrency & Edge Conditions
**Invariants (tested):**
- Exactly one verdict per call, in input order (verified at runtime and in tests, including chunk-boundary sizes 499/500/501).
- Same input gives same output; serial and parallel runs are identical.
- A crashing rule or judge yields REVIEW, never PASS.
- The judge can never overturn a FAIL.
- PASS means no violations; FAIL means at least one.
- Customer words never change a verdict.

**Edge cases:** empty transcripts, SHOUTING, curly apostrophes, ₹ symbol, substrings ("balanced", "compromise"), 10,000-turn and 200,000-character inputs, boundary hours (07:59/08:00, 18:59/19:00). Metamorphic tests make clean calls worse and require the verdict to worsen.

## 6. Empirical Benchmarks
Environment: Windows laptop, 8 logical cores, Python 3.12.8, Docker Desktop. Data: 100,000 synthetic calls, seed 42, ~35% with planted violations.
- Throughput: 6,921 calls/s in Docker (14,242 native), against a need of ~1.2 calls/s.
- Latency (1 core, per call): p50 70 µs, p95 149 µs, p99 315 µs.
- Precision and recall are 1.00 for all six rules. **This is not evidence of real-world accuracy:** the generator and rules share vocabulary, so the data is in-distribution.

## 7. Trade-Off Analysis & Scalability Limits
Memory is traded for simplicity: all calls are loaded in memory. At 10× (1M calls/day) CPU is still ample, but the bottlenecks are (a) holding all calls in memory, (b) real LLM judge latency and cost, (c) cross-call rules such as frequency needing shared state. Remediation: stream calls through a queue (e.g. Kafka) to stateless workers, batch and cache judge requests, and keep per-customer counters in Redis.
Known limits (xfail tests): a negation word anywhere in a line can hide a promise, unlisted threat wording is missed, and non-English is unsupported.

## 8. AI Assistance Audit Log
Tools: Claude (Anthropic) for design and code generation.
**Flawed AI output:** The AI told me to expect 26 passing tests, but I got 27. I counted the test functions in the file myself and found the AI had miscounted by one; the code was fine. I now verify numbers by running them instead of trusting them.