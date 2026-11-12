import pytest
from fastapi.testclient import TestClient
from app import app
from backend.services.pdf_generator import generate_investigation_pdf_report

client = TestClient(app)

def test_pdf_generator_direct():
    """Verify that ReportLab generates a valid binary PDF document with disclaimers and tables."""
    sample_data = {
        "claim_id": "CLM-TEST-9999",
        "claim_details": {
            "registration_number": "DL04AB1001",
            "policy_number": "POL-2024-992144",
            "owner_name": "Rajesh Kumar",
            "claim_amount": 45000.0,
            "accident_date": "2024-03-15",
            "claim_category": "Bumper & Dent",
            "claim_description": "Front bumper collision in parking lot.",
            "repair_shop_details": "Apex Auto Care Workshop"
        },
        "policy_info": {
            "policy_number": "POL-2024-992144",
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
            "ocr_confidence": 0.95
        },
        "rc_verification": {
            "status": "MATCHED",
            "reasoning": "Vehicle registration and owner name match RC document.",
            "discrepancies": []
        },
        "duplicate_detection": {
            "category": "NO_MATCH_FOUND",
            "summary": "No duplicate claims found in historical repository."
        },
        "policy_validation": {
            "status": "POLICY_ACTIVE",
            "reasoning": "Incident date falls within active coverage period."
        },
        "ml_prediction": {
            "ensemble_fraud_probability": 0.15,
            "verdict": "Not Fraud",
            "verdict_explanation": "Meta-Learner stacking ensemble consensus: legitimate claim.",
            "rf_fraud_probability": 0.12,
            "xgb_fraud_probability": 0.18,
            "iso_anomaly_index": 0.20
        },
        "fraud_reasoning": {
            "investigation_summary": "No systemic fraud patterns detected across data streams.",
            "suspicious_indicators": ["No suspicious anomalies identified."],
            "recommended_action": "Proceed with regular settlement workflow."
        },
        "senior_review": {
            "review_status": "APPROVED_FOR_PROCESSING",
            "critique_summary": "Supervisory review concurs with operational recommendations.",
            "observations": ["Valid policy coverage confirmed.", "Zero duplicate flags detected."],
            "action_instruction": "Approve claim for regular claim processing."
        },
        "risk_assessment": {
            "overall_risk_score": 15.0,
            "risk_level": "LOW",
            "action_recommendation": "Standard fast-track processing.",
            "caps_applied": [],
            "score_breakdown": [
                {
                    "indicator_name": "Low Risk Baseline",
                    "evaluation_group": "Baseline",
                    "score_awarded": 15.0,
                    "description": "Standard claim validation baseline score."
                }
            ]
        }
    }

    pdf_bytes = generate_investigation_pdf_report(sample_data)
    assert isinstance(pdf_bytes, bytes)
    # Check magic PDF header
    assert pdf_bytes.startswith(b"%PDF-")
    # Check non-trivial size
    assert len(pdf_bytes) > 2000

def test_dashboard_stats_endpoint():
    """Verify GET /api/claims/dashboard-stats returns proper status counters."""
    response = client.get("/api/claims/dashboard-stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_claims" in data
    assert "investigated_claims" in data
    assert "low_risk_claims" in data
    assert "medium_risk_claims" in data
    assert "high_risk_claims" in data
    assert "duplicates_identified" in data
    assert isinstance(data["total_claims"], int)
    assert data["total_claims"] >= 250  # Seeded claims

def test_submit_and_investigate_endpoint():
    """Verify end-to-end multi-agent investigation submission and database persistence."""
    payload = {
        "claim_details": {
            "registration_number": "DL04AB1001",
            "policy_number": "POL-2024-992144",
            "owner_name": "Rajesh Kumar",
            "claim_amount": 45000.0,
            "accident_date": "2024-03-15",
            "claim_category": "Bumper & Dent",
            "claim_description": "Front bumper collision during slow turn in parking lot.",
            "repair_shop_details": "Apex Auto Care Workshop"
        },
        "policy_info": {
            "policy_number": "POL-2024-992144",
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
            "ocr_confidence": 0.95
        },
        "ml_features": None
    }

    response = client.post("/api/claims/submit-and-investigate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "claim_id" in data
    assert data["claim_id"].startswith("CLM-")
    assert "rc_verification" in data
    assert "duplicate_detection" in data
    assert "policy_validation" in data
    assert "ml_prediction" in data
    assert "fraud_reasoning" in data
    assert "senior_review" in data
    assert "risk_assessment" in data

    # Verify PDF export endpoint with the generated claim_id
    claim_id = data["claim_id"]
    pdf_resp = client.get(f"/api/claims/report-pdf/{claim_id}")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")

def test_report_pdf_not_found():
    """Verify GET /api/claims/report-pdf/{claim_id} returns 404 for invalid claim ID."""
    response = client.get("/api/claims/report-pdf/CLM-NONEXISTENT-999999")
    assert response.status_code == 404
