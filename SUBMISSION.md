Submission Header: Problem 4 – AI Voice Agent Safety & Invariant Verification
Candidate Name: G Panitha Nagaswetha
Institution & Roll Identifier: VIT AP University | 23BCE9999
GitHub Repository Link: https://github.com/Panitha2908/Yubi-assignment
Target Commit Hash: 07db4a7d2d2ed6c04b5d411db299703acf505096f7edc43d1b4e3cea29011212

## 1. Problem Definition

Autonomous voice agents handling collections, wealth advisory, and KYC at 100,000 calls/day (~1.5M turns/day) risk regulatory and security breaches: calling during quiet hours, promising guaranteed returns, using coercive tone, leaking PCI/PII across turns, bypassing consent, and evading filters via Unicode obfuscation. Paid LLM judges add prohibitive latency and cost, while naive keyword checks miss temporal context, numeric checksums, and split-turn leaks.

## 2. Solution Approach with Usecase

**VIGIL** delivers a full-stack compliance platform with two integrated workflows:

1. **Live Ingestion & Safety Gate:** Accepts single calls, bulk JSON, or CSV/JSON uploads (`POST /api/v1/calls/*`), evaluates every turn against configurable SQLAlchemy rules, and applies proportional actions (`ALLOW`, `FLAG`, `REWRITE`, `ESCALATE`, `TERMINATE_CALL`), preserving both original and remediated transcripts.
2. **Audit, Ledger & Benchmark Console:** Persists conversations, provides transcript inspection, verifies a SHA-256 hash-chained ledger with tamper simulation, and runs real labelled benchmarks from the UI.

**Trade-Off & Rationale:** Combining deterministic checks (timezone quiet hours, Luhn checksums, consent state) with an offline sparse char-ngram classifier avoids paid LLM dependencies while keeping per-turn evaluation sub-millisecond.

## 3. User Interface Design

Built with React, TypeScript, Tailwind CSS, and Recharts in a dark navy compliance theme, wired solely to FastAPI APIs:

- **Audit Dashboard:** Live KPIs (calls, turns, projected capacity, avg/P50/P99 latency, labelled recall/precision, conditional ECE/Brier, SHA-256 status), triggered rules table, Recharts analytics, and clickable traces opening a full conversation diff modal.
- **Call Explorer & Ingest:** Search/filter by Call ID, rule, severity, date; upload CSV/JSON; or audit live calls.
- **Policy Rules:** Toggle enforcement/warning-only mode or create custom rules.
- **Ledger & Integrity:** Inspect SHA-256 records and run tamper simulation/restoration.
- **Benchmark Suite:** Run synthetic workloads and compare measured vs. extrapolated capacity.

## 4. System Architecture & Technical Approach

- **Backend & Persistence:** FastAPI + Pydantic v2 + SQLAlchemy 2.0 (`SQLite WAL` locally, PostgreSQL-compatible schemas across `calls`, `turns`, `violations`, `policy_rules`, `audit_ledger`, `benchmark_runs`).
- **Modular Rules (`backend/app/rules/`):** `BaseInvariantRule` subclasses enforce `INV-TIME-001` (`ZoneInfo` quiet hours), `INV-SEM-001` (`SemanticClassifierInterface` via offline `TfidfVectorizer(char_wb 3–5)` + `LogisticRegression`, separating warnings from confirmed breaches), `INV-LTL-002` (adversarial normalizer + coercion rules), `INV-PCI-003` (single/spoken/split-turn Luhn cards, PAN, Aadhaar, CVV/OTP, SSN), and `INV-CONSENT-004` (pre-debit consent & post-opt-out blocking).
- **Tamper-Evident Ledger (`backend/app/audit/ledger.py`):** Chains SHA-256 digests over `seq`, `prev_hash`, payloads, and UTC timestamps, pinpointing `first_corrupted_seq` on mismatch. Local DB chaining is tamper-evident, distinct from external WORM immutability.

## 5. Invariants, Concurrency & Edge Conditions

- **Proportional Gate Precedence:** Only critical rules configured with `TERMINATE_CALL` end calls; `REWRITE`/`ESCALATE` remediate safely.
- **Obfuscation & Split-Turn Coverage:** Detects 8+8 split PCI cards, Cyrillic homoglyphs, and zero-width characters.
- **Concurrency & Idempotency:** Duplicate single calls return `409`; bulk skips duplicates; multi-threaded SQLite WAL + ledger locking pass concurrency tests.
- **Pytest Suite (15 tests):** Covers valid/invalid ingestion, all 5 core rules, multi-violation calls, remediation, tampering/restore, concurrency, 32-turn calls, precision/recall/F1/ECE, and API errors.

## 6. Empirical Benchmarks & Performance Metrics

Measured locally on Python 3.10 (Windows, SQLite WAL, single-process verification engine excluding ASR/TTS I/O and bulk DB commits; synthetic seed `2026`, **10,000 calls / 50,733 turns** across normal, multi-violation, 16-turn, and adversarial workloads):

- **Duration & Throughput:** **17.52 s** -> **570.76 calls/sec**, **2,895.63 turns/sec**.
- **Estimated Daily Capacity (Simulated Linear Extrapolation):** **49,313,578 calls/day** (production concurrency requires horizontal workers).
- **Turn Latency & Memory:** Avg **0.224 ms**, P50 **0.188 ms**, P95 **0.526 ms**, P99 **0.608 ms**; RSS **238.56 MB**.
- **Detection & Calibration (Labelled Synthetic Ground Truth):** Precision **1.0000**, Recall **1.0000**, F1 **1.0000**, ECE **0.0243**, Brier **0.0007**.

## 7. Trade-Off Analysis & Scalability Limits

- **Trade-Offs:** Offline sparse n-gram scoring trades subtle multi-turn sarcasm nuance for zero-API-cost <1 ms latency. SQLite WAL simplifies local execution but serializes writes.
- **10x Bottlenecks & Remediation:** At 1M+ daily calls, single-node DB writes and the in-process ledger lock bottleneck. Remediation: switch `DATABASE_URL` to PostgreSQL with partitioned tables, process via Kafka/Celery workers, and anchor chain heads to external WORM storage.

## 8. AI Assistance Audit Log (Mandatory)

- **Tools Used:** Gemini (Antigravity coding assistant) for scaffolding, tests, and refactoring.
- **Flawed AI Logic Caught & Fixed:**
  1. _Benchmark Calibration & Rounding:_ Initial `LocalSparseSemanticClassifier` used 18 samples (`T=0.70`), producing `0.308` ECE, while `test_benchmark_metrics_precision_recall_f1` compared rounded `calls_per_sec * 86400` against unrounded capacity. Expanded training data, tuned `T=0.50` (`0.024` ECE), and used `pytest.approx`.
  2. _Local Probe Proxy Trap:_ `urllib` on `127.0.0.1` hit system proxy (`HTTP 400`); switched verification probe to `httpx.Client(trust_env=False)`.
