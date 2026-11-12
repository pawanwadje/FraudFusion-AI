import pytest
from fastapi.testclient import TestClient
from app import app
from backend.services.rc_verifier import (
    compare_owner_names, compare_registration_numbers,
    compare_vehicle_make, compare_vehicle_model,
    verify_claim_against_rc
)

client = TestClient(app)

def test_exact_rc_match():
    """Verify clean claim matching valid RC produces MATCHED status with 100 score."""
    claim_data = {
        "registration_number": "DL04AB1001",
        "owner_name": "Rajesh Kumar",
        "vehicle_make": "Honda",
        "vehicle_model": "City",
        "fuel_type": "Petrol",
        "vehicle_class": "Motor Car (LMV)"
    }
    rc_data = {
        "registration_number": "DL04AB1001",
        "owner_name": "Rajesh Kumar",
        "vehicle_make": "Honda",
        "vehicle_model": "City",
        "fuel_type": "PETROL",
        "vehicle_class": "Motor Car (LMV)",
        "overall_confidence": 0.95
    }
    result = verify_claim_against_rc(claim_data, rc_data)
    assert result.overall_status == "MATCHED"
    assert result.match_score == 100.0
    assert "Registration Number" in result.matching_fields
    assert "Owner Name" in result.matching_fields
    assert len(result.mismatching_fields) == 0

def test_name_variations_matching():
    """Verify Indian name order inversion, initials, and typos."""
    # 1. Name component inversion
    sim, status, exp = compare_owner_names("Kumar Rajesh", "Rajesh Kumar")
    assert status == "MATCH"
    assert sim == 1.0

    # 2. Initials match
    sim, status, exp = compare_owner_names("R Kumar", "Rajesh Kumar")
    assert status == "MATCH"
    assert sim >= 0.90

    # 3. Typo in name
    sim, status, exp = compare_owner_names("Rajesh Kumarr", "Rajesh Kumar")
    assert status == "PARTIAL_MATCH"
    assert sim >= 0.85

    # 4. Completely different owner
    sim, status, exp = compare_owner_names("Sunita Rao", "Rajesh Kumar")
    assert status == "MISMATCH"
    assert sim < 0.50

def test_registration_mismatch():
    """Verify mismatched vehicle registration number flags MISMATCH_FOUND."""
    claim_data = {
        "registration_number": "DL04AB1001",
        "owner_name": "Rajesh Kumar",
        "vehicle_make": "Honda",
        "vehicle_model": "City"
    }
    rc_data = {
        "registration_number": "MH01XY9999",
        "owner_name": "Rajesh Kumar",
        "vehicle_make": "Honda",
        "vehicle_model": "City",
        "overall_confidence": 0.90
    }
    result = verify_claim_against_rc(claim_data, rc_data)
    assert result.overall_status == "MISMATCH_FOUND"
    assert "Registration Number" in result.mismatching_fields
    assert "MISMATCH" in result.field_comparisons["registration_number"].status

def test_partial_match_scenario():
    """Verify partial match when registration matches but minor name variance occurs."""
    claim_data = {
        "registration_number": "DL04AB1001",
        "owner_name": "Rajesh Kumarr",
        "vehicle_make": "Honda",
        "vehicle_model": "City",
        "fuel_type": "Petrol"
    }
    rc_data = {
        "registration_number": "DL04AB1001",
        "owner_name": "Rajesh Kumar",
        "vehicle_make": "Honda",
        "vehicle_model": "City",
        "fuel_type": "Petrol",
        "overall_confidence": 0.90
    }
    result = verify_claim_against_rc(claim_data, rc_data)
    assert result.overall_status == "PARTIALLY_MATCHED"
    assert result.match_score >= 80.0

def test_insufficient_data():
    """Verify missing critical fields triggers INSUFFICIENT_DATA."""
    claim_data = {
        "owner_name": "Rajesh Kumar"
    }
    rc_data = {
        "owner_name": "Rajesh Kumar"
    }
    result = verify_claim_against_rc(claim_data, rc_data)
    assert result.overall_status == "INSUFFICIENT_DATA"

def test_low_ocr_confidence_triggers_manual_review():
    """Verify degraded OCR quality triggers MANUAL_REVIEW_REQUIRED."""
    claim_data = {
        "registration_number": "DL04AB1001",
        "owner_name": "Rajesh Kumar",
        "vehicle_make": "Honda",
        "vehicle_model": "City"
    }
    rc_data = {
        "registration_number": "DL04AB1001",
        "owner_name": "Rajesh Kumar",
        "vehicle_make": "Honda",
        "vehicle_model": "City",
        "overall_confidence": 0.42,  # Low confidence
        "is_manual_review_needed": True
    }
    result = verify_claim_against_rc(claim_data, rc_data)
    assert result.overall_status == "MANUAL_REVIEW_REQUIRED"

def test_verify_rc_api_endpoint():
    """Verify FastAPI /api/verification/verify-rc endpoint returns structured JSON."""
    payload = {
        "claim_data": {
            "registration_number": "DL04AB1001",
            "owner_name": "Rajesh Kumar",
            "vehicle_make": "Honda",
            "vehicle_model": "City",
            "fuel_type": "Petrol"
        },
        "rc_data": {
            "registration_number": "DL04AB1001",
            "owner_name": "Rajesh Kumar",
            "vehicle_make": "Honda",
            "vehicle_model": "City",
            "fuel_type": "Petrol",
            "overall_confidence": 0.95
        }
    }
    response = client.post("/api/verification/verify-rc", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["overall_status"] == "MATCHED"
    assert data["match_score"] >= 95.0
    assert "field_comparisons" in data
    assert "disclaimer" in data

