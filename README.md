# FraudFusion AI — Multi-Agent Insurance Claim Fraud Investigation Platform

> **Final-Year Computer Science & Engineering Capstone Project**  
> An enterprise-grade, explainable, multi-agent insurance claim fraud investigation platform integrating pre-trained stacking machine learning models, vehicle Registration Certificate (RC) document OCR extraction, PostgreSQL historical claim tracking, dual-agent supervisory AI review, and automated forensic PDF report generation.

---

## 📌 Executive Summary

Vehicle insurance fraud costs global insurers billions annually and accounts for nearly 10–15% of all insurance payouts. In developing and emerging economies, insurance fraud often involves document tampering, duplicate submissions across policies, and staged accidents immediately following policy inception or prior to expiration.

**FraudFusion AI** is an academic demonstration platform that bridges traditional tabular machine learning with modern multi-agent artificial intelligence. Rather than relying on a single "black-box" model, the platform establishes an explainable **Two-Tier Architecture**:
1. **Tier 1 — Pre-Trained Tabular Stacking Ensemble**: Preserves the existing machine learning pipeline (Random Forest, XGBoost, Isolation Forest, and Logistic Regression Meta-Learner) trained on 15,420 historical claim records.
2. **Tier 2 — Multi-Agent Forensic Investigation Pipeline**: Evaluates real-world claim context through vehicle Registration Certificate (RC) OCR extraction, PostgreSQL historical claim cross-referencing, deterministic policy coverage validation, dual Groq-powered AI agents (Fraud Reasoning + Senior Supervisory Reviewer), a pure Python mathematical risk assessment engine, and ReportLab PDF reporting.

> [!IMPORTANT]
> **Academic Demonstration Notice**: This platform is designed strictly for academic evaluation, final-year college project presentation, and viva voce examination. It is an experimental investigation workflow prototype and **not an officially certified insurance fraud verification or government authentication platform**. It does not access restricted government RTO portals, does not invent missing information, and treats all generated risk scores as prioritized investigation leads.

---

## 📸 Application Interface & Output Demonstration Screenshots

### 1. Multi-Agent Claim Investigation & Forensic Dossier
The core operational view synthesizes vehicle Registration Certificate (RC) OCR extraction, PostgreSQL historical duplicate detection, policy window validation, pre-trained ML ensemble consensus, dual Groq-powered AI agents, and a mathematical risk score breakdown with deduplicated group caps:

![Claim Investigation Platform Dossier](docs/screenshots/claim_investigation_dossier.png)

> **Key Visual Capabilities Demonstrated:**
> - **Unified Header & Viva Presets**: Clean SPA header featuring the `🔄 Reset Demo DB` button with identical typography, glassmorphism styling, and padding matching the 5 viva demonstration scenario buttons.
> - **4 Core Forensic Pillars**: Real-time evaluation across (1) RC Consistency Table with normalized Indian plates, (2) PostgreSQL Duplicate Claim cross-referencing, (3) Policy active coverage timeline, and (4) ML Stacking Ensemble Meta-Learner probability.
> - **Dual-Agent AI Synthesis**: Primary Fraud Reasoning Agent generates structured evidence summaries, while the Senior Investigation Review Officer performs supervisory critique with automated hallucination defenses.
> - **Mathematical Risk Score Breakdown Table**: Anti-overlap deduplicated score matrix showing individual positive weights, evaluation groups, and detailed audit explanations with responsive styling and zero text overflow.

---

### 2. Tabular Machine Learning Prediction & Stacking Analytics
The ML Models (Predict) module allows adjusters and researchers to evaluate claims across 31 tabular features using an ensemble of Random Forest, XGBoost, and Isolation Forest models combined through a Stacking Meta-Learner:

![ML Models Stacking Ensemble Verdict & Analytics](docs/screenshots/ml_models_predict_verdict.png)

> **Key Visual Capabilities Demonstrated:**
> - **Meta-Learner Final Verdict Gauge**: High-contrast, dynamic confidence gauge (`92.1% High-confidence Fraud`) displaying ensemble consensus with automated underwriting directives.
> - **Tri-Model Consensus Cards**: Individual probability distributions for Random Forest, XGBoost, and Isolation Forest anomaly scores.
> - **Explainable Model Analytics**: Top feature importance predictors and comparative model probability charts powered by Chart.js.

---

### 3. Isolation Forest Unsupervised Anomaly Detection Deep-Dive
The Isolation Forest module detects novel, zero-day fraud patterns by isolating anomalous claims through random feature partitioning without relying exclusively on labeled fraud tags:

![Isolation Forest Model Deep-Dive & Anomaly Distribution](docs/screenshots/isolation_forest_deep_dive.png)

> **Key Visual Capabilities Demonstrated:**
> - **Integrated Header Status Pill**: Demonstrates the unified `[ 🟢 FastAPI Active | 🔄 Reset Demo DB ]` side-by-side header component with zero text wrapping.
> - **Live Claim Tested Verdict Banner**: Displays the active claim's anomaly classification against the calibrated 0.4670 decision threshold.
> - **Empirical Anomaly Metrics**: Evaluates 86.93% test accuracy, highlighting its complementary role alongside supervised classifiers.
> - **Hyperparameter Architecture**: Fully documented model configuration (200 isolation trees, `contamination=0.0598` anchored to dataset fraud prevalence, `max_samples=256`).
> - **Anomaly Score Distribution Curve**: Interactive Chart.js visualization mapping score distributions between legitimate policyholders and anomalous outliers.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph Client["Frontend Interface (SPA / Web Dashboard)"]
        UI_Form["Claim Intake & Policy Details"]
        UI_Upload["RC Document Dropzone (PDF / PNG / JPG)"]
        UI_Viva["Viva Demo Scenario Presets (1 to 5)"]
        UI_Dossier["Interactive Investigation Dossier & PDF Export"]
    end

    subgraph Ingestion["Tier 1: Document OCR & Validation"]
        OCR_Engine["OCR Pipeline\n(PyMuPDF + Lightweight OCR Fallback)"]
        Sanitizer["Security Guard\n(Magic Bytes + Masking: Chassis & Engine)"]
    end

    subgraph CorePillars["Tier 2: Multi-Pillar Forensic Analysis Engine"]
        RC_Agent["Pillar 1: RC Consistency Agent\n(Deterministic Indian Name & Plate Matcher)"]
        Dup_Detector["Pillar 2: Duplicate Claim Detector\n(PostgreSQL History + Cross-Matching)"]
        Pol_Validator["Pillar 3: Policy Coverage Validator\n(Active / Inceptional / Pre-Expiry Checks)"]
        ML_Ensemble["Pillar 4: Pre-Trained ML Stacking Ensemble\n(RF + XGBoost + Isolation Forest + Meta-Learner)"]
    end

    subgraph Agents["Tier 3: Dual-Agent AI Supervisory Review (Groq LLM)"]
        Agent_Reasoning["Primary Fraud Reasoning Agent\n(Evidence Synthesizer inside Isolated Prompt Guard)"]
        Agent_Senior["Senior Investigation Review Officer\n(Supervisory Critique + Python Hallucination Defense)"]
        Agent_Fallback["Deterministic Rule-Based Fallback Engine\n(Zero Downtime Guarantee on Network/Rate Limits)"]
    end

    subgraph Scoring["Tier 4: Transparent Risk Assessment Engine"]
        Math_Scorer["Pure Python Mathematical Risk Scorer\n(Anti-Overlap Deduplication Caps)"]
        Weights_JSON["Configurable Weight Matrix v1.0.0\n(risk_weights.json)"]
    end

    subgraph Persistence["Tier 5: Relational Storage & Reporting"]
        Neon_DB[(Neon PostgreSQL Hosted DB\nPsycopg Pooler + Alembic Migrations)]
        PDF_Engine["ReportLab Forensic PDF Generator\n(Masked Identifiers + Disclaimers)"]
    end

    UI_Upload --> Sanitizer --> OCR_Engine --> RC_Agent
    UI_Form --> Dup_Detector & Pol_Validator & ML_Ensemble
    UI_Viva --> UI_Form & UI_Upload

    RC_Agent & Dup_Detector & Pol_Validator & ML_Ensemble --> Agent_Reasoning
    Agent_Reasoning --> Agent_Senior
    Agent_Senior -.-> Agent_Fallback

    RC_Agent & Dup_Detector & Pol_Validator & ML_Ensemble & Agent_Senior --> Math_Scorer
    Weights_JSON -.-> Math_Scorer

    Math_Scorer --> Neon_DB
    Math_Scorer --> PDF_Engine --> UI_Dossier
    Neon_DB --> UI_Dossier
```

---

## 🗄️ Relational Database Schema & Data Models

The system is fully integrated with **Neon PostgreSQL** using SQLAlchemy ORM and Alembic schema migrations.

```mermaid
erDiagram
    HISTORICAL_CLAIMS ||--o{ DUPLICATE_CLAIM_RESULTS : "referenced_by"
    NEW_CLAIMS ||--|| VERIFICATION_REPORTS : "evaluates"
    NEW_CLAIMS ||--o{ DUPLICATE_CLAIM_RESULTS : "triggers"

    HISTORICAL_CLAIMS {
        int id PK
        string claim_id UK "HIST-DEMO-XXXX"
        string policy_number
        string registration_number
        string owner_name
        float claim_amount
        date accident_date
        string claim_category
        string document_hash
        json raw_ml_features
    }

    NEW_CLAIMS {
        int id PK
        string claim_id UK "CLM-2026-XXXX"
        string policy_number
        string registration_number
        string owner_name
        string vehicle_make
        string vehicle_model
        date policy_start_date
        date policy_expiry_date
        date accident_date
        float claim_amount
        string claim_category
        string rc_document_hash
        json raw_ml_features
    }

    DUPLICATE_CLAIM_RESULTS {
        int id PK
        string claim_id FK
        string matched_claim_id
        boolean is_historical
        string match_category "EXACT_DUPLICATE | POTENTIAL_DUPLICATE | REPEATED_CLAIM"
        float similarity_score
        json matching_fields
        string match_reason
    }

    VERIFICATION_REPORTS {
        int id PK
        string claim_id FK UK
        json ocr_extracted_data
        string rc_verification_status
        json rc_verification_details
        string policy_validation_status
        json policy_validation_details
        json ml_prediction_results
        json fraud_reasoning_summary
        json senior_review_summary
        float demonstration_risk_score
        string risk_category "LOW | MEDIUM | HIGH"
        json score_breakdown
        text final_recommendation
        timestamp created_at
    }
```

### Table Roles
- `historical_claims`: Contains **253 pre-seeded demonstration claims**, including anchor test records:
  - `HIST-DEMO-EXACT-001`: Anchor for exact duplicate detection.
  - `HIST-DEMO-REPEAT-002`: Anchor for repeat claimant verification (same vehicle, distinct accident date).
  - `HIST-DEMO-SHOP-003`: Anchor for repair workshop ring cross-matching.
- `new_claims`: Stores newly submitted claims entered via the investigation intake interface.
- `duplicate_claim_results`: Relational ledger recording every duplicate detection match with similarity percentages.
- `verification_reports`: Central investigation audit trail storing OCR extracts, multi-agent critique, mathematical score breakdown, and executive instructions.

---

## 🔬 Core Investigation Pillars & Methodology

### 1. Vehicle RC Document OCR Extraction
- **File Validation**: Content-based magic byte verification (`%PDF-`, `\x89PNG`, `\xff\xd8`) with strict 5MB and 3-page limits.
- **SHA-256 Document Hashing**: Automatically calculates SHA-256 digest of uploaded files for duplicate detection and document tampering checks.
- **Field Extraction**: Deterministically parses 12 RC fields: registration number, owner name, make, model, vehicle class, fuel type, registration date, validity date, colour, chassis number, engine number, and hypothecation details.
- **Indian Vehicle Plate Normalizer**: Normalizes Indian RTO plate alphanumeric strings (e.g., `DL 04 AB 1001` $\rightarrow$ `DL04AB1001`) and resolves common OCR character substitutions (`O`/`Q` $\rightarrow$ `0`, `I`/`L` $\rightarrow$ `1`).
- **PII Privacy Masking**: Enforces strict masking on sensitive vehicle identifiers across all UI views and generated reports:
  - Chassis Number: `XXXXXXXXXXXX3456`
  - Engine Number: `XXXXXXX4567`

### 2. Deterministic RC Verification Agent
- Operates deterministically without LLM ambiguity to compare claim form entries against extracted RC document fields.
- **Indian Name Matcher**:
  - Honorifics stripping: Automatically ignores prefixes (`Mr.`, `Mrs.`, `Shri`, `Dr.`).
  - Token order invariance: `Rajesh Kumar` matches `Kumar Rajesh` with 100% similarity.
  - Initial matching: `R. Kumar` matches `Rajesh Kumar` with 90% confidence.
  - Typo tolerance: Levenshtein similarity ratio $\ge 0.85$.
- **5-Tier Status Classification**:
  - `MATCHED`: All critical vehicle attributes match.
  - `PARTIALLY_MATCHED`: Non-critical field discrepancy or minor owner name typo.
  - `MISMATCH_FOUND`: Conflicting registration number, make, model, or completely different owner.
  - `INSUFFICIENT_DATA`: Missing critical vehicle identifiers on the submitted document.
  - `MANUAL_REVIEW_REQUIRED`: Unresolved discrepancy requiring physical investigator dispatch.

### 3. PostgreSQL Duplicate Claim Detection
Cross-references new claims against both historical records and live submissions:
- **EXACT_DUPLICATE**: Same vehicle registration, policy number, accident date, and claim amount ($\ge 95\%$ similarity).
- **POTENTIAL_DUPLICATE**: Same vehicle or policy with close accident date ($\pm 14$ days) or identical repair workshop.
- **REPEATED_CLAIM (Crucial Distinction)**: Same vehicle involved in an accident with a distinct accident date ($> 30$ days apart). **Adds zero fraud penalty** to avoid penalizing legitimate multi-accident policyholders.
- **NO_MATCH_FOUND**: No historical overlap found.

### 4. Rule-Based Insurance Policy Coverage Validation
- Evaluates accident date against policy start and expiry dates:
  - `POLICY_ACTIVE`: Loss occurred within valid active coverage dates.
  - `POLICY_NOT_STARTED`: Loss occurred prior to policy start date.
  - `POLICY_EXPIRED`: Loss occurred after coverage lapsed.
- **Special Underwriting Flags**:
  - `is_inceptional_claim`: Accident occurred within 7 days of policy inception (classic fraud pattern).
  - `is_pre_expiry_claim`: Accident occurred within 7 days of policy expiration.

### 5. Pre-Trained Tabular Stacking Ensemble (Zero-Drift Guarantee)
- Evaluates 31 raw claim features through a 104-encoded feature vector:
  - **Random Forest**: 250 balanced trees capturing complex policyholder interactions.
  - **XGBoost**: 150 boosted trees with `scale_pos_weight=15.69` for maximum fraud recall (89.73%).
  - **Isolation Forest**: 200 random isolation trees detecting novel anomalies.
  - **Logistic Regression Meta-Learner**: Fuses base model outputs into an ensemble probability.
- **Strict Boundary**: The 31 tabular ML features remain 100% independent from the OCR/RC fields. Outputs are synthesized at the investigation scoring layer.

### 6. Dual-Agent AI Review System (Groq API)
- **Prompt Injection Defense**: All untrusted user descriptions and OCR text excerpts are quarantined inside `<untrusted_user_data>` blocks with explicit system instructions to ignore embedded adversarial prompts.
- **Primary Fraud Reasoning Agent**: Synthesizes evidence across all four pillars into a structured Pydantic report.
- **Senior Investigation Review Officer**: Evaluates primary reasoning against raw facts, performs an independent critique, and assigns a supervisory outcome (`APPROVED_FOR_PROCESSING`, `REQUIRES_MANUAL_REVIEW`, `INVESTIGATION_FLAGGED`).
- **Python Hallucination Guard**: Cross-verifies reviewer claims against input facts to filter out LLM hallucinations.
- **Deterministic Fallbacks**: If the Groq API is unavailable or rate-limited (HTTP 429), the system seamlessly executes pure-Python fallback reasoning.

### 7. Explainable Mathematical Risk Assessment Engine
- Pure Python deterministic scoring engine driven by externalized weights ([backend/risk_weights.json](file:///C:/Users/ASUS/FraudFusion%20AI/backend/risk_weights.json) v1.0.0).
- **Anti-Overlap Group Deduplication Caps**:
  - RC Verification Group: Capped at **35.0**.
  - Duplicate Detection Group: Capped at **35.0**.
  - Policy Coverage Group: Capped at **25.0**.
  - Machine Learning Group: Capped at **20.0**.
  - Overall Total: Capped at **100.0**.
- **Risk Bands**:
  - `LOW` (0.0 to 24.99): Cleared for fast-track processing.
  - `MEDIUM` (25.0 to 49.99): Operational manual adjuster review recommended.
  - `HIGH` (50.0 to 100.0): Critical fraud risk; formal investigation dispatched.

---

## 📊 Empirical Machine Learning Model Evaluation

Evaluated on the holdout test partition ($N = 3,084$ claims, 20% stratified test split from `dataset/fraud_oracle.csv`):

| Model Architecture | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Test Confusion Matrix `[TN, FP, FN, TP]` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Random Forest Classifier** | **91.60%** | **27.44%** | 24.32% | **25.79%** | **0.8424** | 0.2392 | `[2780, 119, 140, 45]` |
| **XGBoost Classifier** | 63.85% | 13.27% | **90.81%** | 23.16% | 0.8339 | 0.2283 | `[1801, 1098, 17, 168]` |
| **Isolation Forest (Anomaly)** | 86.93% | 7.75% | 10.81% | 9.03% | 0.4954 | 0.0649 | `[2661, 238, 165, 20]` |
| **Meta-Learner Stacking Ensemble**| 64.53% | 13.32% | **89.19%** | **23.17%** | **0.8417** | **0.2537**| `[1825, 1074, 20, 165]` |

---

## 🎓 Faculty Viva Demonstration Scenarios

The platform includes **5 preset viva demonstration scenarios** accessible via one-click buttons on the web UI or via the automated demonstration runner script:

| # | Demo Scenario | Primary Fault / Evidence | Expected RC Status | Expected Duplicate | Expected Policy | Risk Band |
|---|---|---|---|---|---|:---:|
| **1** | **Clean Legitimate Claim** | Matching RC, active policy, no duplicates, normal amount. | `MATCHED` | `NO_MATCH_FOUND` | `POLICY_ACTIVE` | **LOW** (< 25) |
| **2** | **RC Mismatch (Fake Document)** | Foreign vehicle registration and different owner name. | `MISMATCH_FOUND` | `NO_MATCH_FOUND` | `POLICY_ACTIVE` | **MEDIUM** (35-45) |
| **3** | **Exact Duplicate Submission** | Matches seeded claim `HIST-DEMO-EXACT-001` (same reg, policy, date, amount). | `MATCHED` | `EXACT_DUPLICATE` | `POLICY_ACTIVE` | **HIGH** (55-65) |
| **4** | **Expired Policy Claim** | Loss occurred 3 months after policy expiration. | `MATCHED` | `NO_MATCH_FOUND` | `POLICY_EXPIRED` | **MEDIUM / HIGH** |
| **5** | **Combined High Risk** | Total loss claim 2 days after inception, mismatched RC, high value. | `MISMATCH_FOUND` | `POTENTIAL_DUP` | `INCEPTIONAL` | **HIGH** ($\ge 85$) |

### Running the Automated Viva Demo CLI
To execute all 5 scenarios sequentially and generate real PDF demonstration reports:
```powershell
python scripts/run_faculty_demo.py
```
Generated reports will be saved to `demo_reports/CLM-2026-XXXX.pdf`.

---

## 🛠️ Installation & Local Setup

### 1. Prerequisites
- Python 3.10+ (tested on Python 3.13)
- Neon PostgreSQL database instance (or local PostgreSQL)
- Optional: Groq API Key for live AI review (deterministic fallback functions without API key)

### 2. Environment Configuration
Create a `.env` file in the project root (refer to `.env.example`):
```env
# Neon PostgreSQL Connection URL
DATABASE_URL=postgresql+psycopg://username:password@ep-sample-host.ap-southeast-1.aws.neon.tech/neondb?sslmode=require

# Direct connection for Alembic migrations
DATABASE_URL_DIRECT=postgresql+psycopg://username:password@ep-sample-host.ap-southeast-1.aws.neon.tech/neondb?sslmode=require

# Groq API Configuration
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b

APP_ENV=development
```

### 3. Install Package Dependencies
```powershell
pip install -r requirements.txt
```

### 4. Run Database Migrations
```powershell
alembic upgrade head
```

### 5. Seed Historical Demonstration Claims
Seed 253 synthetic historical claims (idempotent; safe to re-run):
```powershell
python scripts/seed_historical_claims.py
```

### 6. Run the Application
Start the Uvicorn ASGI server:
```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 5000 --reload
```
Navigate to `http://127.0.0.1:5000` in your web browser.

> [!TIP]
> **Live Cloud Deployment**: [https://fraudfusion-ai.onrender.com/](https://fraudfusion-ai.onrender.com/)

---

## 🧪 Comprehensive Automated Testing

Run the full pytest suite (55 tests covering all tiers):
```powershell
python -m pytest tests/ -v
```

### Test Coverage Breakdown
- `tests/test_ml_regression.py`: Artifact integrity, sample endpoints, predict regression, model details (4 tests).
- `tests/test_database.py`: Connection, table existence, seeding idempotency, duplicate prevention (4 tests).
- `tests/test_ocr.py`: Magic bytes, file size limits, PII masking, Indian RTO plate normalization, date parsing, RapidOCR/PaddleOCR image extractions, valid/invalid extractions (11 tests).
- `tests/test_rc_verification.py`: Exact match, fuzzy name matching, token inversion, initials, mismatch handling, manual review triggers (7 tests).
- `tests/test_duplicate_policy.py`: Exact duplicate, repeat claim distinction, potential duplicates, policy states, inceptional/pre-expiry flags (10 tests).
- `tests/test_agents.py`: Prompt sanitization, deterministic fallbacks, hallucination checks, repeat claim recognition, live agent calls (7 tests).
- `tests/test_risk_scorer.py`: Weight matrix loading, risk bands, anti-overlap caps, repeat claim zero-penalty, HTTP endpoint (8 tests).
- `tests/test_reports.py`: Binary PDF generation, dashboard stats, end-to-end dossier submission, PDF download streaming (4 tests).

### Live 12-Feature System Verification
Run the live integration suite against the running server (`http://127.0.0.1:5000`):
```powershell
python scripts/verify_live_system.py
```

---

## 🚢 Production Deployment

### Docker Deployment
The project includes a production-ready `Dockerfile`:
```bash
docker build -t fraudfusion-ai .
docker run -p 5000:5000 --env-file .env fraudfusion-ai
```

### Render Cloud Deployment
1. Connect GitHub repository to Render.
2. Select **Web Service** environment: **Python 3**.
3. Build Command: `pip install -r requirements.txt && alembic upgrade head`
4. Start Command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
5. Configure Environment Variables in Render Dashboard (`DATABASE_URL`, `DATABASE_URL_DIRECT`, `GROQ_API_KEY`, `GROQ_MODEL`).

---

## ⚖️ Ethical Considerations & Limitations

1. **Academic Demonstration Scope**: Designed for university evaluation and viva examination. It is not an officially certified insurance fraud detection or government verification platform.
2. **Presumption of Innocence**: High risk scores signify anomalous data points warranting prioritized human investigation, **not a definitive legal finding of fraud**.
3. **Synthetic Dataset Context**: The 31 tabular ML features originate from the historical `fraud_oracle.csv` benchmark. They are intentionally kept decoupled from Indian vehicle registration documents to avoid domain transfer bias.
4. **Data Privacy**: No real personally identifiable information (PII) is stored. Sensitive vehicle identifiers are masked prior to presentation.

---

## 👥 Contributors & Acknowledgements

- **Developed as a Final-Year Computer Science & Engineering Capstone Project**.
- **Technologies**: Python, FastAPI, Scikit-Learn, XGBoost, SQLAlchemy, Alembic, Neon PostgreSQL, ReportLab, PyMuPDF, Groq API, Chart.js.
