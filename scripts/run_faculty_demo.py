"""
FraudFusion AI — Faculty Viva Demonstration Runner
---------------------------------------------------
This script runs the 5 standard demonstration scenarios through the live
FastAPI application, executing:
  1. OCR consistency verification
  2. PostgreSQL historical duplicate detection
  3. Insurance policy coverage validation
  4. Pre-trained ML stacking ensemble prediction
  5. Multi-Agent AI synthesis & senior supervisory critique (Groq LLM)
  6. Mathematical explainable risk assessment engine (anti-overlap capped)
  7. ReportLab PDF investigation dossier generation

Usage:
  python scripts/run_faculty_demo.py
"""

import os
import sys
import uuid
import random
from pathlib import Path
from fastapi.testclient import TestClient

# Ensure root directory is on sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import app, load_artifacts, models, get_sample_claims

def get_demo_scenarios():
    clean_suffix = uuid.uuid4().hex[:4].upper()
    mismatch_suffix = uuid.uuid4().hex[:4].upper()
    expired_suffix = uuid.uuid4().hex[:4].upper()
    samples = get_sample_claims()
    
    return [
    {
        "name": "Scenario 1: Clean Claim (Low Risk)",
        "description": "Legitimate claim with matching RC, active policy, no historical duplicates, and low ML fraud probability.",
        "expected_risk": "LOW",
        "payload": {
            "claim_details": {
                "registration_number": f"DL09AA{clean_suffix}",
                "policy_number": f"POL-2024-CLN{clean_suffix}",
                "owner_name": "Rajesh Kumar",
                "claim_amount": 32000.0,
                "accident_date": "2024-05-10",
                "claim_category": "Bumper & Dent",
                "claim_description": "Small dent on rear bumper during reverse parking in residential lot.",
                "repair_shop_details": "Speed Motors Workshop"
            },
            "policy_info": {
                "policy_number": f"POL-2024-CLN{clean_suffix}",
                "policy_start_date": "2024-01-01",
                "policy_expiry_date": "2024-12-31",
                "accident_date": "2024-05-10"
            },
            "rc_data": {
                "registration_number": f"DL09AA{clean_suffix}",
                "owner_name": "Rajesh Kumar",
                "vehicle_make": "Honda",
                "vehicle_model": "Civic",
                "vehicle_class": "LMV",
                "fuel_type": "Petrol",
                "chassis_number": "XXXXXXXXXXXX1001",
                "engine_number": "XXXXXXX1001",
                "ocr_confidence": 0.98
            },
            "raw_ml_features": samples["legit_sample"]
        }
    },
    {
        "name": "Scenario 2: RC Mismatch (Fake / Foreign Document)",
        "description": "Vehicle and owner information on uploaded RC document conflicts with claim form submission.",
        "expected_risk": "MEDIUM",
        "payload": {
            "claim_details": {
                "registration_number": f"DL07BC{mismatch_suffix}",
                "policy_number": f"POL-2024-MIS{mismatch_suffix}",
                "owner_name": "Rajesh Kumar",
                "claim_amount": 85000.0,
                "accident_date": "2024-06-20",
                "claim_category": "Total Loss",
                "claim_description": "Engine stalled in flash water flooding causing mechanical seizure.",
                "repair_shop_details": "City Care Garage"
            },
            "policy_info": {
                "policy_number": f"POL-2024-MIS{mismatch_suffix}",
                "policy_start_date": "2024-01-01",
                "policy_expiry_date": "2024-12-31",
                "accident_date": "2024-06-20"
            },
            "rc_data": {
                "registration_number": "MH12DE9999",
                "owner_name": "Suresh Patil",
                "vehicle_make": "Hyundai",
                "vehicle_model": "Creta",
                "vehicle_class": "LMV",
                "fuel_type": "Diesel",
                "chassis_number": "XXXXXXXXXXXX9999",
                "engine_number": "XXXXXXX9999",
                "ocr_confidence": 0.95
            },
            "raw_ml_features": samples["legit_sample"]
        }
    },
    {
        "name": "Scenario 3: Exact Duplicate Claim (Historical Match)",
        "description": "Matches seeded historical claim HIST-DEMO-EXACT-001 (same vehicle, policy, accident date, and amount).",
        "expected_risk": "HIGH",
        "payload": {
            "claim_details": {
                "registration_number": "DL04AB1001",
                "policy_number": "POL-992144",
                "owner_name": "Rajesh Kumar",
                "claim_amount": 45000.0,
                "accident_date": "2024-03-15",
                "claim_category": "Bumper & Dent",
                "claim_description": "Front bumper collision damage matching previous claim submission.",
                "repair_shop_details": "Apex Auto Care Workshop"
            },
            "policy_info": {
                "policy_number": "POL-992144",
                "policy_start_date": "2024-01-01",
                "policy_expiry_date": "2024-12-31",
                "accident_date": "2024-03-15"
            },
            "rc_data": {
                "registration_number": "DL04AB1001",
                "owner_name": "Rajesh Kumar",
                "vehicle_make": "Honda",
                "vehicle_model": "Civic",
                "vehicle_class": "LMV",
                "fuel_type": "Petrol",
                "chassis_number": "XXXXXXXXXXXX1001",
                "engine_number": "XXXXXXX1001",
                "ocr_confidence": 0.97
            },
            "raw_ml_features": samples["fraud_sample"]
        }
    },
    {
        "name": "Scenario 4: Expired Policy (Coverage Lapsed)",
        "description": "Accident occurred after policy period expired. Core policy rule violation flagged.",
        "expected_risk": "MEDIUM",
        "payload": {
            "claim_details": {
                "registration_number": f"KA05MN{expired_suffix}",
                "policy_number": f"POL-2023-EXP{expired_suffix}",
                "owner_name": "Priya Nair",
                "claim_amount": 62000.0,
                "accident_date": "2024-03-25",
                "claim_category": "Third Party Collision",
                "claim_description": "Side door impact collision occurring after policy lapsed.",
                "repair_shop_details": "Metro Car Clinic"
            },
            "policy_info": {
                "policy_number": f"POL-2023-EXP{expired_suffix}",
                "policy_start_date": "2023-01-01",
                "policy_expiry_date": "2023-12-31",
                "accident_date": "2024-03-25"
            },
            "rc_data": {
                "registration_number": f"KA05MN{expired_suffix}",
                "owner_name": "Priya Nair",
                "vehicle_make": "Maruti Suzuki",
                "vehicle_model": "Swift",
                "vehicle_class": "LMV",
                "fuel_type": "Petrol",
                "chassis_number": "XXXXXXXXXXXX5566",
                "engine_number": "XXXXXXX5566",
                "ocr_confidence": 0.96
            },
            "raw_ml_features": samples["legit_sample"]
        }
    },
    {
        "name": "Scenario 5: Combined High Risk (Multi-Signal Fraud)",
        "description": "Multi-signal anomaly: Inceptional claim (2 days after inception), RC mismatch, high claim amount, and supervisory review flag.",
        "expected_risk": "HIGH",
        "payload": {
            "claim_details": {
                "registration_number": "DL01AB1234",
                "policy_number": "POL-2024-998877",
                "owner_name": "Amit Verma",
                "claim_amount": 195000.0,
                "accident_date": "2024-01-03",
                "claim_category": "Total Loss",
                "claim_description": "Severe total loss crash claiming full policy valuation 2 days after inception with mismatched RC document.",
                "repair_shop_details": "Highway Fast Track Repairs"
            },
            "policy_info": {
                "policy_number": "POL-2024-998877",
                "policy_start_date": "2024-01-01",
                "policy_expiry_date": "2024-12-31",
                "accident_date": "2024-01-03"
            },
            "rc_data": {
                "registration_number": "DL01AB9999",
                "owner_name": "Vikram Singh",
                "vehicle_make": "Toyota",
                "vehicle_model": "Fortuner",
                "vehicle_class": "SUV",
                "fuel_type": "Diesel",
                "chassis_number": "XXXXXXXXXXXX9999",
                "engine_number": "XXXXXXX9999",
                "ocr_confidence": 0.94
            },
            "raw_ml_features": samples["fraud_sample"]
        }
    }
]

def main():
    print("=" * 80)
    print(" FRAUDFUSION AI — VIVA EXAMINATION AUTOMATED DEMONSTRATION RUNNER")
    print(" Academic Demonstration Platform • Final Year Computer Science Project")
    print("=" * 80)
    print("\n[+] Initializing FastAPI client and loading ML model artifacts...")

    if not models:
        load_artifacts()

    client = TestClient(app)
    output_dir = ROOT_DIR / "demo_reports"
    output_dir.mkdir(exist_ok=True)

    summary_table = []
    scenarios = get_demo_scenarios()

    for i, sc in enumerate(scenarios, 1):
        print(f"\n--- Running [{i}/5]: {sc['name']} ---")
        print(f"    Intent: {sc['description']}")

        res = client.post("/api/claims/submit-and-investigate", json=sc["payload"])
        if res.status_code != 200:
            print(f"    [!] Error: Investigation request failed with HTTP {res.status_code}")
            print(f"        Detail: {res.text}")
            continue

        data = res.json()
        claim_id = data["claim_id"]
        rc_status = data["rc_verification"].get("overall_status") or data["rc_verification"].get("status", "UNKNOWN")
        dup_category = data["duplicate_detection"].get("highest_match_category") or data["duplicate_detection"].get("category", "NO_MATCH_FOUND")
        pol_status = data["policy_validation"].get("status", "UNKNOWN")
        
        ml_ens_prob = data["ml_prediction"]["ensemble"]["raw_prob"] if "ensemble" in data.get("ml_prediction", {}) else 0.15
        risk = data["risk_assessment"]
        risk_score = risk.get("final_score") if "final_score" in risk else risk.get("overall_risk_score", 0.0)
        risk_level = risk.get("risk_category") or risk.get("risk_level", "LOW")
        senior_verdict = data["senior_review"].get("review_status") or data["senior_review"].get("final_recommendation", "REVIEWED")

        # Fetch and verify PDF generation
        pdf_res = client.get(f"/api/claims/report-pdf/{claim_id}")
        pdf_saved = False
        pdf_path = output_dir / f"{claim_id}.pdf"
        if pdf_res.status_code == 200 and pdf_res.content.startswith(b"%PDF-"):
            pdf_path.write_bytes(pdf_res.content)
            pdf_saved = True

        print(f"    -> Claim ID:         {claim_id}")
        print(f"    -> RC Verification:  {rc_status}")
        print(f"    -> Duplicate Check:  {dup_category}")
        print(f"    -> Policy Validity:  {pol_status}")
        print(f"    -> ML Ensemble Prob: {ml_ens_prob * 100:.1f}%")
        print(f"    -> Senior AI Review: {senior_verdict}")
        print(f"    -> Demo Risk Score:  {risk_score:.1f}/100 ({risk_level} RISK)")
        print(f"    -> PDF Report:       {'Generated & Saved: ' + str(pdf_path.name) if pdf_saved else 'FAILED'}")

        summary_table.append({
            "num": i,
            "scenario": sc["name"].split(":")[0],
            "claim_id": claim_id,
            "rc": rc_status,
            "dup": dup_category,
            "policy": pol_status,
            "score": f"{risk_score:.1f}",
            "risk": risk_level,
            "expected": sc["expected_risk"],
            "pdf": "OK" if pdf_saved else "ERR"
        })

    # Print summary grid
    print("\n" + "=" * 90)
    print(" VIVA DEMONSTRATION SCENARIO EXECUTION MATRIX")
    print("=" * 90)
    header = f"{'#':<3} | {'Scenario':<12} | {'Claim ID':<15} | {'RC Match':<14} | {'Duplicate':<16} | {'Policy':<10} | {'Score':<6} | {'Band':<8} | {'PDF'}"
    print(header)
    print("-" * 90)
    for r in summary_table:
        row = f"{r['num']:<3} | {r['scenario']:<12} | {r['claim_id']:<15} | {r['rc']:<14} | {r['dup']:<16} | {r['policy']:<10} | {r['score']:<6} | {r['risk']:<8} | {r['pdf']}"
        print(row)
    print("=" * 90)
    print(f"\n[+] Demonstration complete! Generated PDF investigation reports saved to:\n    {output_dir.resolve()}\n")

if __name__ == "__main__":
    main()
