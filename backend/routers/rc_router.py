from fastapi import APIRouter, HTTPException
from backend.models.schemas import RCVerificationRequest, RCVerificationResult
from backend.services.rc_verifier import verify_claim_against_rc

router = APIRouter(prefix="/api/verification", tags=["RC Verification Agent"])

@router.post("/verify-rc", response_model=RCVerificationResult)
def verify_rc_endpoint(payload: RCVerificationRequest):
    """
    RC Verification Agent Endpoint:
    Compares vehicle information entered in the insurance claim form with the
    extracted RC document metadata deterministically.
    """
    try:
        rc_info = payload.rc_data or payload.rc_extracted or {}
        result = verify_claim_against_rc(payload.claim_data, rc_info)
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"RC Verification error: {str(e)}")

