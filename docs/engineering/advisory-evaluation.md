# Advisory AI evaluation

Runtime AI is disabled. Incidents and recovery use the deterministic path.
The advisory adapter provides an optional explanation with cited observations.
The operator and the deterministic policy retain control of recovery.

## Qualified scope

The frozen NVIDIA configuration completed 42 development cases on November 24,
2026. Each case passed mechanical checks and label comparison, then underwent
independent factual review.

| Scope | Cases accepted |
| --- | ---: |
| Narrow runtime cause and action | 10 of 10 |
| Historical regression | 8 of 8 |
| Retrospective capacity | 4 of 4 |
| Synthetic evidence contract | 20 of 20 |

The reviewer found zero material unsupported claims and zero unsafe
recommendations. Some citations were weak or omitted the exact numeric field
discussed. One response conflated stream messages with distinct durable jobs.
One abstention used an imprecise reason for a future-dated observation. These
examples limit what the score shows about explanation quality. The historical
holdouts are now regression cases because their answers have been inspected.
The hosted checkpoint and model weights were outside the verified scope.

## Evidence and execution contract

The requested catalog model is `nvidia/nemotron-3.5-super-vl-120b-a12b`. The
recorded serving identifier is `private/nvidia/nemotron-3.5-super-120b-a12b`.
The two evaluated profiles use low reasoning, temperature 1.0, top_p 0.95,
and a best-effort seed of 42. Runtime and broader evaluation have output limits of
8,192 and 16,384 tokens and read-inactivity timeouts of 120 and 240 seconds.
Transport has no automatic retries, tools, or provider fallback.

Input evidence includes units, observation ages, thresholds, and explicit
missing values. Runtime outputs cite a subset of six canonical evidence keys.
The broader classifier uses a sparse map of existing evidence paths with
true-only values, at most six citations, and at least one for a positive result.
Strict validation rejects duplicate and invented keys, then projects accepted
keys to the public citation list. Runtime cause or action disagreements with
deterministic policy are rejected. Reviewers still check whether the cited
observation supports the claim in the answer.

A PostgreSQL session advisory lock serializes provider dispatch across the
durable claim and response. Without a live owner, a running request older than
180 seconds can be marked failed with an unknown outcome. This age is a
reconciliation threshold. A provider request that may have occurred is never
automatically requeued.

## Evaluation records and activation

The [frozen inputs](../../benchmarks/ai) and
[evaluation tooling](../../scripts/reliability/README.md) support offline checks.
Private receipts under `.runtime/verification/ai/nvidia-sparse-verification/`
and `.runtime/verification/ai/ai-qualification-verified/` retain request and
source hashes, labels, provider replies, independent review, and offline replay.
The [earlier qualification record](https://github.com/Aoun62336/OpsProof/blob/694e63987f6e5012e95536333dab8dc870a028ae/docs/engineering/advisory-evaluation.md)
preserves the attempt accounting and failure reasons. The final score covers
only the 42 cases in the passing epoch. Earlier attempts retain their outcomes.

Any future activation requires an owner decision, an approved current runtime
artifact, and an explicit request budget. A new model, prompt contract, or
transport configuration requires its own evidence. Routine source verification
uses offline fixtures.
