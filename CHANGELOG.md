# FraudFusion AI — Project Enhancement Change Log

## [Phase 0] - Repository Inspection & Architectural Analysis
- Date: 2026-11-12
- Scope: Read-only inspection of repository, ML model artifact validation, feature-mapping analysis, and Render deployment feasibility.
- Key Findings:
  - Validated 4 core ML models (`RandomForestClassifier`, `XGBClassifier`, `IsolationForest`, `LogisticRegression` meta-learner).
  - Recorded model artifact SHA-256 checksums to guarantee zero drift.
  - Formulated strict separation between 31 raw ML features (Canadian/US dataset context) and new investigation features (Indian RC and claim context).
  - Selected PyMuPDF and lightweight OCR strategy for Render Free/Starter 512MB RAM compatibility.

## [Phase 1] - Neon PostgreSQL Database Integration & Historical Claim Seeding
- Date: 2026-11-12
- Branch: `phase-1-database-integration` (Commit: `6c9d27e`)
- Scope: Relational database configuration, ORM models, migrations, and idempotent synthetic data seeding.
- Changes Implemented:
  - Configured PostgreSQL connection with `psycopg` driver (`postgresql+psycopg://`) and connection pooling parameters (`pool_pre_ping=True`, `pool_recycle=300`).
  - Implemented automatic direct connection derivation (`DATABASE_URL_DIRECT`) for Alembic schema migrations to bypass PgBouncer pooler limits on Neon.
  - Created declarative SQLAlchemy ORM models in `backend/models/db_models.py`:
    - `historical_claims`: 253 seeded claims with indexed registration, policy, accident date, and document hash.
    - `new_claims`: Stores live submitted claims with RC metadata, dates, amounts, and raw ML features.
    - `duplicate_claim_results`: Relational table tracking duplicate detection outcomes and similarity metrics.
    - `verification_reports`: Central investigation record storing OCR extractions, RC verification matrix, policy validation, multi-agent reasoning, and transparent risk score.
  - Configured Alembic and generated migration `648aaa9d361d_create_initial_claim_tables.py`; successfully executed `alembic upgrade head` on Neon.
  - Created standalone idempotent seed script `scripts/seed_historical_claims.py` generating 250 diverse synthetic claims plus 3 anchor demo records (`HIST-DEMO-EXACT-001`, `HIST-DEMO-REPEAT-002`, `HIST-DEMO-SHOP-003`).
  - Added comprehensive test suite:
    - `tests/test_database.py` (connection, table existence, seeding idempotency, new claim insertion, duplicate prevention).
    - `tests/test_ml_regression.py` (model artifact verification, sample claims endpoint, predict endpoint regression, model details).
  - Environment security: Updated `.gitignore` to prevent credential exposure; created `.env.example` with placeholder values.

## [Phase 2] - Vehicle RC Document OCR Extraction
- Date: 2026-11-12
- Branch: `phase-2-rc-ocr`
- Scope: File upload security, magic bytes validation, PyMuPDF text layer parsing, Tesseract image OCR fallback, Indian RC normalization, sensitive data masking.
- Changes Implemented:
  - Built content-based file validation via magic bytes (`%PDF-`, `\x89PNG`, `\xff\xd8`) with 5 MB file size and 3-page PDF limits.
  - Implemented SHA-256 document hashing for tamper detection and duplicate matching.
  - Developed deterministic parser in `backend/services/ocr_service.py` targeting all 12 RC fields: registration number, owner name, make, model, vehicle class, fuel type, registration date, validity date, colour, chassis number, engine number, and hypothecation.
  - Built Indian vehicle registration normalizer resolving OCR character confusions (e.g., `O`/`Q` -> `0`, `I`/`L` -> `1`).
  - Added multi-format date parser handling `DD/MM/YYYY`, `DD-MM-YYYY`, `DD MMM YYYY`, and `YYYY-MM-DD`.
  - Enforced sensitive data masking for chassis and engine numbers (`XXXXXXXXXXXX3456`, `XXXXXXX4567`).
  - Implemented per-field confidence scoring and missing field detection.
  - Created FastAPI router in `backend/routers/ocr_router.py` serving `POST /api/ocr/extract-rc`.
  - Mounted `ocr_router` in `app.py` while leaving all existing ML endpoints untouched.
  - Generated synthetic RC test fixtures (`sample_rc_valid.pdf`, `sample_rc_valid.png`, `sample_rc_mismatch.pdf`, `sample_rc_missing.pdf`) via `scripts/generate_test_rc_fixtures.py`.
  - Added comprehensive unit tests in `tests/test_ocr.py` (magic bytes, size limits, masking, normalization, valid extraction, missing fields, API upload, error handling).

## [Phase 3] - RC Verification Agent
- Date: 2026-11-12
- Branch: `phase-3-rc-verification`
- Scope: Deterministic comparison engine, Indian name fuzzy matching, registration normalization, verification status classification, and REST API.
- Changes Implemented:
  - Developed deterministic verification engine in `backend/services/rc_verifier.py`.
  - Implemented multi-stage Indian owner name matcher handling honorifics removal, inverted token order (`Kumar Rajesh` vs `Rajesh Kumar`), initials (`R Kumar` vs `Rajesh Kumar`), and SequenceMatcher fuzzy similarity.
  - Implemented registration number comparison with normalized equality and OCR character confusion tolerance.
  - Implemented vehicle manufacturer (make), model, fuel type, and vehicle class comparison matrices.
  - Built 5-tier verification status classification: `MATCHED`, `PARTIALLY_MATCHED`, `MISMATCH_FOUND`, `INSUFFICIENT_DATA`, `MANUAL_REVIEW_REQUIRED`.
  - Created FastAPI router in `backend/routers/rc_router.py` serving `POST /api/verification/verify-rc`.
  - Mounted `rc_router` in `app.py` while preserving existing prediction endpoints.
  - Added comprehensive unit tests in `tests/test_rc_verification.py` (exact match, name variations, registration mismatch, partial match, missing info, low OCR confidence, API endpoint).

## [Phase 4] - Duplicate Claim Detection & Policy Validation
- Date: 2026-11-12
- Branch: `phase-4-duplicate-policy`
- Scope: PostgreSQL duplicate query cross-referencing, multi-tier matching classification, date arithmetic coverage validation, and REST API.
- Changes Implemented:
  - Developed PostgreSQL-backed duplicate detector in `backend/services/duplicate_detector.py` querying `historical_claims` and `new_claims`.
  - Implemented 4-tier duplicate classification: `EXACT_DUPLICATE` (hash/details match), `POTENTIAL_DUPLICATE` (near-date/profile similarity), `REPEATED_CLAIM` (same vehicle, distinct accident date), and `NO_MATCH_FOUND`.
  - Enforced critical distinction: distinct accident dates for the same vehicle are accurately recognized as legitimate repeat history rather than duplicate submissions.
  - Developed deterministic rule-based policy coverage validator in `backend/services/policy_validator.py` verifying accident dates against coverage windows (`POLICY_ACTIVE`, `POLICY_NOT_STARTED`, `POLICY_EXPIRED`, `INSUFFICIENT_DATA`).
  - Added inceptional risk flag ($\le 7$ days from inception) and pre-expiry risk flag ($\le 7$ days before expiration).
  - Created FastAPI router in `backend/routers/investigation_router.py` serving `POST /api/investigation/check-duplicates` and `POST /api/investigation/validate-policy`.
  - Mounted `investigation_router` in `app.py`.
  - Added comprehensive unit tests in `tests/test_duplicate_policy.py` (10 tests covering exact duplicates, repeat claims, near-date duplicates, clean claims, active/not started/expired policies, inceptional flags, and API endpoints).

## [Phase 5] - AI Reasoning & Senior Review Agents
- Date: 2026-11-12
- Branch: `phase-5-ai-agents`
- Scope: Groq LLM integration, prompt injection defense, Fraud Reasoning Agent, Senior Investigation Review Agent, Python hallucination defense, deterministic fallbacks.
- Changes Implemented:
  - Integrated Groq API SDK with configured LLM and strict 15-second timeouts.
  - Implemented prompt injection defense: untrusted user narrative and OCR excerpts are strictly isolated inside `<untrusted_user_data>` blocks with system instructions to ignore embedded commands.
  - Developed `run_fraud_reasoning_agent` in `backend/services/agent_service.py` to synthesize evidence across ML, RC verification, duplicate detection, and policy coverage into structured Pydantic JSON.
  - Developed `run_senior_review_agent` acting as an independent Senior Claims Investigation Officer evaluating reasoning against raw evidence and classifying outcomes (`APPROVED_FOR_PROCESSING`, `REQUIRES_MANUAL_REVIEW`, `INSUFFICIENT_EVIDENCE`, `INVESTIGATION_FLAGGED`).
  - Implemented automated Python post-check hallucination defense (`verify_agent_facts`) verifying that reviewer statements cite actual facts present in input evidence.
  - Implemented full deterministic fallback engines for both agents ensuring zero downtime if the Groq API is unavailable or times out.
  - Created FastAPI router in `backend/routers/agent_router.py` serving `POST /api/agents/analyze`, `POST /api/agents/fraud-reasoning`, and `POST /api/agents/senior-review`.
  - Mounted `agent_router` in `app.py`.
  - Added comprehensive unit tests in `tests/test_agents.py` (7 tests covering sanitization, deterministic fallbacks, hallucination detection, repeat claim distinction, live multi-agent execution, and API endpoints).

## [Phase 6] - Explainable Risk Assessment Engine
- Date: 2026-11-12
- Branch: `phase-6-risk-assessment`
- Scope: Transparent Python mathematical scoring, configurable JSON weights, anti-overlap deduplication caps, score breakdown, and REST API.
- Changes Implemented:
  - Created versioned configuration file `backend/risk_weights.json` (v1.0.0) defining base indicator weights, group caps, and risk bands.
  - Developed pure Python deterministic mathematical scorer in `backend/services/risk_scorer.py` (strictly zero LLM calculation or alteration of scores).
  - Enforced anti-overlap rules preventing double-counting of related evidence:
    - RC Verification group capped at 35.0 (registration mismatch + multiple mismatches do not compound to 50).
    - Duplicate Evidence group capped at 35.0 (exact duplicate takes precedence over potential duplicate).
    - Repeat vehicle claims with distinct accident dates add zero duplicate penalty.
    - Policy group capped at 25.0.
    - ML group capped at 20.0.
    - Overall score capped at 100.0.
  - Implemented 3-tier risk classification: `LOW` (0–24.99), `MEDIUM` (25–49.99), and `HIGH` (50–100.0).
  - Attached mandatory disclosure: *"Demonstration Investigation Risk Score – Not a Fraud Probability"*.
  - Added endpoint `POST /api/investigation/calculate-risk` in `backend/routers/investigation_router.py`.
  - Added comprehensive unit tests in `tests/test_risk_scorer.py` (7 tests covering config loading, risk bands, anti-overlap caps, repeat claim zero-penalty, and HTTP API).






