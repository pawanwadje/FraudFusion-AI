from typing import Dict, Any
from fastapi import APIRouter, HTTPException
from backend.models.schemas import (
    FraudReasoningResult, SeniorReviewResult, MultiAgentInvestigationResult
)
from backend.services.agent_service import (
    run_fraud_reasoning_agent, run_senior_review_agent, run_multi_agent_investigation
)

router = APIRouter(prefix="/api/agents", tags=["AI Investigation Agents"])

@router.post("/analyze", response_model=MultiAgentInvestigationResult)
def run_multi_agent_analysis_endpoint(evidence: Dict[str, Any]):
    """
    Executes the dual-agent investigation workflow:
    1. Fraud Reasoning Agent synthesizes all deterministic evidence into structured findings.
    2. Senior Investigation Review Agent independently critiques the findings against raw evidence.
    3. Python post-check verifies factual integrity against hallucinations.
    """
    try:
        return run_multi_agent_investigation(evidence)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Agent analysis failure: {str(e)}")

@router.post("/fraud-reasoning", response_model=FraudReasoningResult)
def run_fraud_reasoning_endpoint(evidence: Dict[str, Any]):
    """Execute primary Fraud Reasoning Agent."""
    try:
        return run_fraud_reasoning_agent(evidence)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fraud reasoning failure: {str(e)}")

@router.post("/senior-review", response_model=SeniorReviewResult)
def run_senior_review_endpoint(payload: Dict[str, Any]):
    """
    Execute Senior Investigation Review Agent.
    Expects payload containing 'evidence' and 'reasoning_output'.
    """
    try:
        evidence = payload.get("evidence", {})
        raw_reasoning = payload.get("reasoning_output", {})
        reasoning_obj = FraudReasoningResult(**raw_reasoning) if raw_reasoning else run_fraud_reasoning_agent(evidence)
        return run_senior_review_agent(evidence, reasoning_obj)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Senior review failure: {str(e)}")

