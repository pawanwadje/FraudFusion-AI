import pytest
from fastapi.testclient import TestClient
from app import app
from backend.services.risk_scorer import calculate_demonstration_risk_score, load_risk_config
from backend.models.schemas import RiskAssessmentResult

client = TestClient(app)

def test_load_risk_config():
    """Verify loading of configurable weights and versioning."""
    config = load_risk_config()
    assert config["version"] == "1.0.0"
    assert "base_weights" in config
    assert "caps" in config
    assert "Demonstration Investigation Risk Score" in config["label"]

def test_clean_claim_low_risk_band():
    """Verify clean claim produces LOW risk score (0-24.9)."""
    evidence = {
        "ml_predictions": {"ensemble": {"raw_prob": 0.12}},
        "rc_verification": {"overall_status": "MATCHED", "mismatching_fields": []},
        "duplicate_detection": {"highest_match_category": "NO_MATCH_FOUND"},
        "policy_validation": {"status": "POLICY_ACTIVE"}
    }
    result = calculate_demonstration_risk_score(evidence)
    assert result.risk_category == "LOW"
    assert result.final_score < 25.0
    assert result.final_score == 0.0

def test_medium_risk_band_scenario():
    """Verify claim with moderate ML risk and inceptional policy edge produces MEDIUM score (25-49.9)."""
    evidence = {
        "ml_predictions": {"ensemble": {"raw_prob": 0.55}},  # +10
        "rc_verification": {"overall_status": "MATCHED", "mismatching_fields": []},
        "duplicate_detection": {"highest_match_category": "POTENTIAL_DUPLICATE"}, # +15
        "policy_validation": {"status": "POLICY_ACTIVE", "inceptional_flag": True} # +10
    }
    # 10 + 15 + 10 = 35.0 -> MEDIUM band
    result = calculate_demonstration_risk_score(evidence)
    assert result.risk_category == "MEDIUM"
    assert 25.0 <= result.final_score < 50.0
    assert result.final_score == 35.0

def test_high_risk_band_scenario():
    """Verify multi-signal severe fraud indicators produce HIGH score (50-100)."""
    evidence = {
        "ml_predictions": {"ensemble": {"raw_prob": 0.85}},  # +20
        "rc_verification": {
            "overall_status": "MISMATCH_FOUND",
            "mismatching_fields": ["Registration Number", "Owner Name"]
        },  # 30 + 20 = 50 -> capped at 35
        "duplicate_detection": {"highest_match_category": "EXACT_DUPLICATE"}, # +35
        "policy_validation": {"status": "POLICY_EXPIRED"} # +25
    }
    # Raw: 20 + 50 + 35 + 25 = 130. Capped subtotal: 20 + 35 + 35 + 25 = 115 -> capped at 100.
    result = calculate_demonstration_risk_score(evidence)
    assert result.risk_category == "HIGH"
    assert result.final_score == 100.0
    assert result.raw_score == 130.0
    assert len(result.applied_caps) >= 2

def test_anti_overlap_cap_rc_mismatches():
    """
    ANTI-OVERLAP TEST: Verify that registration mismatch (30) + multiple mismatches (20)
    do NOT double-count to 50, but are strictly capped at 35.
    """
    evidence = {
        "ml_predictions": {"ensemble": {"raw_prob": 0.10}},
        "rc_verification": {
            "overall_status": "MISMATCH_FOUND",
            "mismatching_fields": ["Registration Number", "Owner Name", "Vehicle Model"]
        },
        "duplicate_detection": {"highest_match_category": "NO_MATCH_FOUND"},
        "policy_validation": {"status": "POLICY_ACTIVE"}
    }
    result = calculate_demonstration_risk_score(evidence)
    # RC raw points = 30 + 20 = 50. Capped at 35.
    assert result.final_score == 35.0
    assert result.raw_score == 50.0
    assert any("RC Verification group capped at 35.0" in cap for cap in result.applied_caps)

def test_repeated_claim_adds_zero_risk_penalty():
    """
    REPEATED CLAIM IS NOT FRAUD: Verify that REPEATED_CLAIM status adds 0 risk points.
    """
    evidence = {
        "ml_predictions": {"ensemble": {"raw_prob": 0.10}},
        "rc_verification": {"overall_status": "MATCHED", "mismatching_fields": []},
        "duplicate_detection": {"highest_match_category": "REPEATED_CLAIM"},
        "policy_validation": {"status": "POLICY_ACTIVE"}
    }
    result = calculate_demonstration_risk_score(evidence)
    assert result.final_score == 0.0
    assert result.risk_category == "LOW"

def test_calculate_risk_api_endpoint():
    """Verify FastAPI /api/investigation/calculate-risk endpoint."""
    evidence = {
        "ml_predictions": {"ensemble": {"raw_prob": 0.15}},
        "rc_verification": {"overall_status": "MATCHED", "mismatching_fields": []},
        "duplicate_detection": {"highest_match_category": "NO_MATCH_FOUND"},
        "policy_validation": {"status": "POLICY_ACTIVE"}
    }
    response = client.post("/api/investigation/calculate-risk", json=evidence)
    assert response.status_code == 200
    data = response.json()
    assert "final_score" in data
    assert "risk_category" in data
    assert data["label"] == "Demonstration Investigation Risk Score – Not a Fraud Probability"
    assert "score_breakdown" in data

