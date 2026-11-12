from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models.schemas import (
    DuplicateDetectionResult, PolicyValidationResult, PolicyValidationRequest, RiskAssessmentResult
)
from backend.services.duplicate_detector import detect_duplicates
from backend.services.policy_validator import validate_insurance_policy
from backend.services.risk_scorer import calculate_demonstration_risk_score

router = APIRouter(prefix="/api/investigation", tags=["Investigation & Policy Modules"])

@router.post("/check-duplicates", response_model=DuplicateDetectionResult)
def check_duplicates_endpoint(claim_data: Dict[str, Any], db: Session = Depends(get_db)):
    """
    Search historical and previous claims in PostgreSQL for duplicate or repeat submissions.
    Distinguishes exact duplicates, potential duplicates, and repeat vehicle claims.
    """
    try:
        result = detect_duplicates(claim_data, db)
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Duplicate detection error: {str(e)}")

@router.post("/validate-policy", response_model=PolicyValidationResult)
def validate_policy_endpoint(payload: PolicyValidationRequest):
    """
    Deterministic rule-based policy validation:
    Verifies that the accident date falls strictly within the active policy coverage window.
    """
    try:
        result = validate_insurance_policy(
            payload.policy_start_date,
            payload.policy_expiry_date,
            payload.accident_date
        )
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Policy validation error: {str(e)}")

@router.post("/calculate-risk", response_model=RiskAssessmentResult)
def calculate_risk_endpoint(evidence: Dict[str, Any]):
    """
    Pure Python Mathematical Risk Assessment:
    Calculates the demonstration investigation risk score with configurable weights,
    anti-overlap caps, and transparent score explanations.
    """
    try:
        result = calculate_demonstration_risk_score(evidence)
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Risk scoring error: {str(e)}")

