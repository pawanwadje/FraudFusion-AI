import pytest
from datetime import date
from fastapi.testclient import TestClient
from app import app
from backend.database import SessionLocal
from backend.services.duplicate_detector import detect_duplicates
from backend.services.policy_validator import validate_insurance_policy

client = TestClient(app)

def test_exact_duplicate_detection():
    """Verify exact duplicate matching against seeded historical anchor claim HIST-DEMO-EXACT-001."""
    session = SessionLocal()
    try:
        # Match HIST-DEMO-EXACT-001: Reg DL04AB1001, Policy POL-992144, Date 2024-03-15, Amount 45000.00
        claim_data = {
            "registration_number": "DL04AB1001",
            "policy_number": "POL-992144",
            "accident_date": "2024-03-15",
            "claim_amount": 45000.00,
            "claim_category": "Bumper & Dent",
            "rc_document_hash": "a1b2c3d4e5f600112233445566778899aabbccddeeff00112233445566778899"
        }
        result = detect_duplicates(claim_data, session)
        assert result.has_duplicate is True
        assert result.highest_match_category == "EXACT_DUPLICATE"
        assert result.highest_similarity_score >= 0.95
        assert any(m.matched_claim_id == "HIST-DEMO-EXACT-001" for m in result.matches)
    finally:
        session.close()

def test_repeated_claim_same_vehicle_different_date():
    """
    CRUCIAL DISTINCTION: Verify that the same vehicle with a different accident date
    is classified as REPEATED_CLAIM, NOT an exact duplicate!
    """
    session = SessionLocal()
    try:
        # Match HIST-DEMO-REPEAT-002: Reg MH12CD2002, Date in DB was 2023-11-10
        # New claim for same vehicle on 2024-08-20 (distinct accident date > 9 months later)
        claim_data = {
            "registration_number": "MH12CD2002",
            "policy_number": "POL-NEW-2024",
            "accident_date": "2024-08-20",
            "claim_amount": 32000.00,
            "claim_category": "Own Damage"
        }
        result = detect_duplicates(claim_data, session)
        assert result.highest_match_category == "REPEATED_CLAIM"
        assert result.has_duplicate is False  # Repeat claimant, not a fraudulent duplicate submission!
        assert any(m.matched_claim_id == "HIST-DEMO-REPEAT-002" for m in result.matches)
    finally:
        session.close()

def test_potential_duplicate_near_date():
    """Verify claim with same vehicle and accident date within 3 days is flagged POTENTIAL_DUPLICATE."""
    session = SessionLocal()
    try:
        # HIST-DEMO-EXACT-001 has date 2024-03-15. We submit for 2024-03-17 (2 days later)
        claim_data = {
            "registration_number": "DL04AB1001",
            "policy_number": "POL-DIFF-1122",
            "accident_date": "2024-03-17",
            "claim_amount": 44000.00
        }
        result = detect_duplicates(claim_data, session)
        assert result.has_duplicate is True
        assert result.highest_match_category in ["EXACT_DUPLICATE", "POTENTIAL_DUPLICATE"]
    finally:
        session.close()

def test_no_match_found_clean_claim():
    """Verify completely new vehicle and policy returns NO_MATCH_FOUND."""
    session = SessionLocal()
    try:
        claim_data = {
            "registration_number": "GA01ZZ9999",
            "policy_number": "POL-NEVER-SEEN-0000",
            "accident_date": "2025-01-10",
            "claim_amount": 18000.00
        }
        result = detect_duplicates(claim_data, session)
        assert result.has_duplicate is False
        assert result.highest_match_category == "NO_MATCH_FOUND"
        assert result.matches_count == 0
    finally:
        session.close()

def test_policy_active():
    """Verify accident date within policy window returns POLICY_ACTIVE."""
    res = validate_insurance_policy(
        policy_start_date="2024-01-01",
        policy_expiry_date="2024-12-31",
        accident_date="2024-06-15"
    )
    assert res.status == "POLICY_ACTIVE"
    assert res.is_valid is True
    assert res.inceptional_flag is False
    assert res.pre_expiry_flag is False

def test_policy_not_started():
    """Verify accident date before policy inception returns POLICY_NOT_STARTED."""
    res = validate_insurance_policy(
        policy_start_date="2024-06-01",
        policy_expiry_date="2025-05-31",
        accident_date="2024-05-15"
    )
    assert res.status == "POLICY_NOT_STARTED"
    assert res.is_valid is False
    assert res.days_difference == 17  # 17 days before inception

def test_policy_expired():
    """Verify accident date after policy expiration returns POLICY_EXPIRED."""
    res = validate_insurance_policy(
        policy_start_date="2023-01-01",
        policy_expiry_date="2023-12-31",
        accident_date="2024-01-10"
    )
    assert res.status == "POLICY_EXPIRED"
    assert res.is_valid is False
    assert res.days_difference == 10  # 10 days after expiry

def test_policy_inceptional_and_pre_expiry_flags():
    """Verify flags for accidents right after inception or right before expiration."""
    # Inception flag (accident on day 3)
    res_inc = validate_insurance_policy(
        policy_start_date="2024-01-01",
        policy_expiry_date="2024-12-31",
        accident_date="2024-01-04"
    )
    assert res_inc.status == "POLICY_ACTIVE"
    assert res_inc.inceptional_flag is True

    # Pre-expiry flag (accident 2 days before expiry)
    res_exp = validate_insurance_policy(
        policy_start_date="2024-01-01",
        policy_expiry_date="2024-12-31",
        accident_date="2024-12-29"
    )
    assert res_exp.status == "POLICY_ACTIVE"
    assert res_exp.pre_expiry_flag is True

def test_policy_insufficient_data():
    """Verify missing dates return INSUFFICIENT_DATA."""
    res = validate_insurance_policy(
        policy_start_date="2024-01-01",
        policy_expiry_date=None,
        accident_date="2024-06-15"
    )
    assert res.status == "INSUFFICIENT_DATA"
    assert res.is_valid is False

def test_investigation_api_endpoints():
    """Verify FastAPI investigation endpoints work over HTTP."""
    # 1. Policy validate endpoint
    res_pol = client.post("/api/investigation/validate-policy", json={
        "policy_start_date": "2024-01-01",
        "policy_expiry_date": "2024-12-31",
        "accident_date": "2024-05-20"
    })
    assert res_pol.status_code == 200
    assert res_pol.json()["status"] == "POLICY_ACTIVE"

    # 2. Duplicate check endpoint
    res_dup = client.post("/api/investigation/check-duplicates", json={
        "registration_number": "GA01ZZ9999",
        "policy_number": "POL-NONEXISTENT",
        "accident_date": "2024-05-20",
        "claim_amount": 10000.0
    })
    assert res_dup.status_code == 200
    assert res_dup.json()["highest_match_category"] == "NO_MATCH_FOUND"

