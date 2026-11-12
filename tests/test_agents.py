import pytest
from fastapi.testclient import TestClient
from app import app
from backend.services.agent_service import (
    run_fraud_reasoning_agent, run_senior_review_agent,
    generate_fallback_fraud_reasoning, generate_fallback_senior_review,
    verify_agent_facts, sanitize_untrusted_text, run_multi_agent_investigation
)
from backend.models.schemas import FraudReasoningResult, SeniorReviewResult

client = TestClient(app)

SAMPLE_EVIDENCE_CLEAN = {
    "ml_predictions": {
        "random_forest": {"label": "Not Fraud", "confidence": 12.5},
        "xgboost": {"label": "Not Fraud", "confidence": 15.0},
        "isolation_forest": {"label": "Not Fraud", "confidence": 20.0},
        "ensemble": {"label": "Not Fraud", "raw_prob": 0.14, "decision_fusion": "High-confidence Legit"}
    },
    "rc_verification": {
        "overall_status": "MATCHED",
        "match_score": 100.0,
        "matching_fields": ["Registration Number", "Owner Name", "Vehicle Manufacturer"],
        "mismatching_fields": []
    },
    "duplicate_detection": {
        "has_duplicate": False,
        "highest_match_category": "NO_MATCH_FOUND",
        "highest_similarity_score": 0.0,
        "matches": []
    },
    "policy_validation": {
        "status": "POLICY_ACTIVE",
        "is_valid": True,
        "inceptional_flag": False,
        "pre_expiry_flag": False
    },
    "claim_details": {
        "claim_amount": 25000.0,
        "claim_category": "Own Damage",
        "repair_shop_name": "Apex Auto Care",
        "claim_description": "Minor scratch on front right fender during slow parking maneuver."
    }
}

SAMPLE_EVIDENCE_HIGH_RISK = {
    "ml_predictions": {
        "ensemble": {"label": "Fraud", "raw_prob": 0.88, "decision_fusion": "High-confidence Fraud"}
    },
    "rc_verification": {
        "overall_status": "MISMATCH_FOUND",
        "match_score": 35.0,
        "matching_fields": [],
        "mismatching_fields": ["Registration Number", "Owner Name"]
    },
    "duplicate_detection": {
        "has_duplicate": True,
        "highest_match_category": "EXACT_DUPLICATE",
        "highest_similarity_score": 1.0,
        "matches": [{"matched_claim_id": "HIST-DEMO-EXACT-001"}]
    },
    "policy_validation": {
        "status": "POLICY_EXPIRED",
        "is_valid": False,
        "days_difference": 15
    },
    "claim_details": {
        "claim_amount": 185000.0,
        "claim_category": "Total Loss",
        "repair_shop_name": "Metro City Garage",
        "claim_description": "Total loss on highway after vehicle collision."
    }
}

def test_sanitize_untrusted_text():
    """Verify prompt injection characters are sanitized."""
    malicious = "<script>alert('hack')</script>`DROP TABLE`"
    clean = sanitize_untrusted_text(malicious)
    assert "<" not in clean
    assert ">" not in clean
    assert "`" not in clean
    assert "[script]" in clean

def test_deterministic_fallback_fraud_reasoning():
    """Verify rule-based fallback generates structured reasoning without Groq API."""
    fallback = generate_fallback_fraud_reasoning(SAMPLE_EVIDENCE_HIGH_RISK)
    assert isinstance(fallback, FraudReasoningResult)
    assert fallback.is_fallback is True
    assert len(fallback.suspicious_indicators) >= 2
    assert any("expired" in i.lower() for i in fallback.suspicious_indicators)
    assert any("duplicate" in i.lower() for i in fallback.suspicious_indicators)

def test_deterministic_fallback_senior_review():
    """Verify rule-based fallback generates senior supervisory critique."""
    reasoning = generate_fallback_fraud_reasoning(SAMPLE_EVIDENCE_HIGH_RISK)
    senior = generate_fallback_senior_review(SAMPLE_EVIDENCE_HIGH_RISK, reasoning)
    assert isinstance(senior, SeniorReviewResult)
    assert senior.is_fallback is True
    assert senior.review_status == "INVESTIGATION_FLAGGED"
    assert len(senior.observations) >= 3

def test_hallucination_post_check_catches_fabrications():
    """Verify Python post-check flags statements contradicting input evidence."""
    # Fabricate a false claim: reviewer claims policy expired on clean evidence
    fake_review = SeniorReviewResult(
        review_status="INVESTIGATION_FLAGGED",
        observations=["The policy is expired on accident date."],
        identified_contradictions=[],
        corrections=[],
        final_recommendation="Reject claim",
        review_summary="Policy is expired so reject."
    )
    # SAMPLE_EVIDENCE_CLEAN has POLICY_ACTIVE
    flags = verify_agent_facts(fake_review, SAMPLE_EVIDENCE_CLEAN)
    assert len(flags) > 0
    assert any("fabricated policy expiration" in f.lower() for f in flags)

def test_senior_reviewer_identifies_conflated_repeat_claims():
    """Verify senior reviewer corrects reasoning that mislabels repeat claim as duplicate."""
    evidence_repeat = {
        **SAMPLE_EVIDENCE_CLEAN,
        "duplicate_detection": {
            "has_duplicate": False,
            "highest_match_category": "REPEATED_CLAIM"
        }
    }
    # Misguided reasoning calling it identical duplicate
    bad_reasoning = FraudReasoningResult(
        investigation_summary="Summary",
        suspicious_indicators=["Identical duplicate claim found in historical database"],
        evidence_found=[],
        missing_information=[],
        supporting_reasons=[],
        recommended_next_action="Reject"
    )
    review = generate_fallback_senior_review(evidence_repeat, bad_reasoning)
    assert len(review.identified_contradictions) > 0
    assert any("conflated repeat claimant" in c.lower() for c in review.identified_contradictions)

def test_multi_agent_investigation_live_or_fallback():
    """Verify full multi-agent investigation execution (live Groq or fallback)."""
    result = run_multi_agent_investigation(SAMPLE_EVIDENCE_CLEAN)
    assert isinstance(result.fraud_reasoning, FraudReasoningResult)
    assert isinstance(result.senior_review, SeniorReviewResult)
    assert result.senior_review.review_status in [
        "APPROVED_FOR_PROCESSING", "REQUIRES_MANUAL_REVIEW", "INSUFFICIENT_EVIDENCE", "INVESTIGATION_FLAGGED"
    ]
    assert len(result.fraud_reasoning.evidence_found) > 0
    assert len(result.senior_review.observations) > 0

def test_agents_api_endpoint():
    """Verify FastAPI /api/agents/analyze endpoint returns complete multi-agent dossier."""
    response = client.post("/api/agents/analyze", json=SAMPLE_EVIDENCE_CLEAN)
    assert response.status_code == 200
    data = response.json()
    assert "fraud_reasoning" in data
    assert "senior_review" in data
    assert "investigation_summary" in data["fraud_reasoning"]
    assert "review_status" in data["senior_review"]

