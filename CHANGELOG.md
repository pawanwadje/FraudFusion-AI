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
