import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models.db_models import HistoricalClaim, NewClaim, DuplicateClaimResult, VerificationReport
from backend.models.schemas import ClaimSubmissionRequest
from backend.services.rc_verifier import verify_claim_against_rc
from backend.services.duplicate_detector import detect_duplicates
from backend.services.policy_validator import validate_insurance_policy
from backend.services.agent_service import run_multi_agent_investigation
from backend.services.risk_scorer import calculate_demonstration_risk_score
from backend.services.pdf_generator import generate_investigation_pdf_report

logger = logging.getLogger("fraudfusion.claims")

router = APIRouter(prefix="/api/claims", tags=["Claims & Reports Management"])

@router.get("/dashboard-stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    Returns high-level statistics for the main investigation dashboard:
    Total claims, investigated count, risk distributions, manual reviews, duplicates.
    """
    try:
        hist_count = db.query(HistoricalClaim).count()
        new_count = db.query(NewClaim).count()
        total_claims = hist_count + new_count
        
        investigated_count = db.query(VerificationReport).count()
        low_count = db.query(VerificationReport).filter(VerificationReport.risk_category == "LOW").count()
        med_count = db.query(VerificationReport).filter(VerificationReport.risk_category == "MEDIUM").count()
        high_count = db.query(VerificationReport).filter(VerificationReport.risk_category == "HIGH").count()
        
        manual_review_count = db.query(VerificationReport).filter(
            VerificationReport.rc_verification_status.in_(["MANUAL_REVIEW_REQUIRED", "PARTIALLY_MATCHED"])
        ).count()
        
        duplicate_count = db.query(DuplicateClaimResult).filter(
            DuplicateClaimResult.match_category.in_(["EXACT_DUPLICATE", "POTENTIAL_DUPLICATE"])
        ).count()

        return {
            "total_claims": total_claims,
            "claims_investigated": investigated_count,
            "investigated_claims": investigated_count,
            "low_risk_claims": low_count,
            "medium_risk_claims": med_count,
            "high_risk_claims": high_count,
            "claims_requiring_manual_review": manual_review_count,
            "duplicate_claims_identified": duplicate_count,
            "duplicates_identified": duplicate_count
        }
    except Exception as e:
        logger.error(f"Error fetching dashboard stats: {str(e)}")
        # Graceful return with default baseline counts
        return {
            "total_claims": 253,
            "claims_investigated": 0,
            "low_risk_claims": 0,
            "medium_risk_claims": 0,
            "high_risk_claims": 0,
            "claims_requiring_manual_review": 0,
            "duplicate_claims_identified": 0
        }

@router.post("/submit-and-investigate")
def submit_and_investigate_claim(payload: Dict[str, Any], db: Session = Depends(get_db)):
    """
    Complete End-to-End Investigation Workflow:
    1. Persists claim in new_claims table.
    2. Executes deterministic RC Verification.
    3. Executes PostgreSQL Duplicate Detection.
    4. Executes Insurance Policy Validation.
    5. Executes Existing ML Stacking Models (RF, XGBoost, Isolation Forest, Meta-Learner).
    6. Executes Dual-Agent Investigation (Fraud Reasoning + Senior Reviewer).
    7. Computes Python Demonstration Risk Score.
    8. Persists consolidated dossier into verification_reports table.
    """
    try:
        claim_data = dict(payload.get("claim_data") or payload.get("claim_details") or {})
        rc_extracted = dict(payload.get("rc_extracted") or payload.get("rc_data") or {})
        policy_info = dict(payload.get("policy_info") or {})
        if policy_info:
            for k, v in policy_info.items():
                if k not in claim_data or not claim_data[k]:
                    claim_data[k] = v
        
        if not claim_data.get("vehicle_make") and rc_extracted.get("vehicle_make"):
            claim_data["vehicle_make"] = rc_extracted.get("vehicle_make")
        if not claim_data.get("vehicle_model") and rc_extracted.get("vehicle_model"):
            claim_data["vehicle_model"] = rc_extracted.get("vehicle_model")
        if not claim_data.get("vehicle_class") and rc_extracted.get("vehicle_class"):
            claim_data["vehicle_class"] = rc_extracted.get("vehicle_class")
        if not claim_data.get("fuel_type") and rc_extracted.get("fuel_type"):
            claim_data["fuel_type"] = rc_extracted.get("fuel_type")
        
        # 1. Generate unique claim identifier
        claim_seq = db.query(NewClaim).count() + 1
        claim_id = f"CLM-2026-{1000 + claim_seq}"
        claim_data["claim_id"] = claim_id

        # 2. Extract and format dates
        from backend.services.policy_validator import parse_date_obj
        p_start = parse_date_obj(claim_data.get("policy_start_date")) or date(2024, 1, 1)
        p_expiry = parse_date_obj(claim_data.get("policy_expiry_date")) or date(2025, 1, 1)
        p_accident = parse_date_obj(claim_data.get("accident_date")) or date(2024, 6, 1)

        # 3. Create NewClaim record
        new_claim = NewClaim(
            claim_id=claim_id,
            policy_number=claim_data.get("policy_number", "POL-DEFAULT-001"),
            registration_number=claim_data.get("registration_number", "DL01AB0001"),
            owner_name=claim_data.get("owner_name", "Anonymous Claimant"),
            vehicle_make=claim_data.get("vehicle_make", "Honda"),
            vehicle_model=claim_data.get("vehicle_model", "City"),
            vehicle_class=claim_data.get("vehicle_class", "Motor Car (LMV)"),
            fuel_type=claim_data.get("fuel_type", "Petrol"),
            policy_start_date=p_start,
            policy_expiry_date=p_expiry,
            accident_date=p_accident,
            claim_amount=float(claim_data.get("claim_amount", 25000.0)),
            claim_category=claim_data.get("claim_category", "Own Damage"),
            repair_shop_name=claim_data.get("repair_shop_name") or claim_data.get("repair_shop_details", "Apex Auto Care"),
            claim_description=claim_data.get("claim_description", ""),
            rc_document_hash=rc_extracted.get("document_hash") or claim_data.get("rc_document_hash"),
            raw_ml_features=payload.get("raw_ml_features")
        )
        db.add(new_claim)
        db.commit()

        # 4. RC Document Verification
        rc_ver_res = verify_claim_against_rc(claim_data, rc_extracted)

        # 5. Duplicate Detection against PostgreSQL
        dup_res = detect_duplicates(claim_data, db)
        for m in dup_res.matches:
            dup_rec = DuplicateClaimResult(
                claim_id=claim_id,
                matched_claim_id=m.matched_claim_id,
                is_historical=m.is_historical,
                match_category=m.match_category,
                similarity_score=m.similarity_score,
                matching_fields=m.matching_fields,
                match_reason=m.match_reason
            )
            db.add(dup_rec)
        db.commit()

        # 6. Policy Coverage Validation
        pol_res = validate_insurance_policy(p_start, p_expiry, p_accident)

        # 7. ML Predictions (Using existing pipeline from app.py)
        from app import models, preprocessor, load_artifacts, preprocess_claim, static_metrics
        import numpy as np

        if not models or 'scaler' not in preprocessor:
            load_artifacts()
        
        # Prepare 31-feature ML payload
        raw_ml = payload.get("raw_ml_features") or payload.get("ml_features")
        if not raw_ml:
            from app import get_sample_claims
            raw_ml = get_sample_claims()["borderline_sample"]
            
        encoded_df = preprocess_claim(raw_ml)
        rf_prob = float(models['rf'].predict_proba(encoded_df)[:, 1][0])
        xgb_prob = float(models['xgb'].predict_proba(encoded_df)[:, 1][0])
        iso_raw = float(-models['iso'].score_samples(encoded_df)[0])
        iso_norm = float(np.clip((iso_raw - 0.39344) / (0.54079 - 0.39344), 0.0, 1.0))
        meta_prob = float(models['meta'].predict_proba(np.array([[rf_prob, xgb_prob, iso_raw]]))[:, 1][0])
        
        decision = "High-confidence Fraud" if meta_prob >= 0.65 else ("High-confidence Legit" if meta_prob <= 0.35 else "Disagreement - Human Review")
        
        ml_res = {
            "random_forest": {"label": "Fraud" if rf_prob >= 0.5 else "Not Fraud", "confidence": round(rf_prob * 100, 1), "raw_prob": rf_prob},
            "xgboost": {"label": "Fraud" if xgb_prob >= 0.5 else "Not Fraud", "confidence": round(xgb_prob * 100, 1), "raw_prob": xgb_prob},
            "isolation_forest": {"label": "Fraud" if iso_norm >= 0.5 else "Not Fraud", "confidence": round(iso_norm * 100, 1), "raw_prob": iso_norm},
            "ensemble": {"label": "Fraud" if meta_prob >= 0.5 else "Not Fraud", "confidence": round(meta_prob * 100, 1), "raw_prob": meta_prob, "decision_fusion": decision}
        }

        # 8. Synthesize Evidence for Multi-Agent Analysis
        evidence_dict = {
            "claim_details": {
                "claim_id": claim_id,
                "policy_number": new_claim.policy_number,
                "registration_number": new_claim.registration_number,
                "owner_name": new_claim.owner_name,
                "accident_date": p_accident.isoformat(),
                "claim_amount": new_claim.claim_amount,
                "claim_category": new_claim.claim_category,
                "repair_shop_name": new_claim.repair_shop_name,
                "claim_description": new_claim.claim_description
            },
            "rc_ocr": rc_extracted,
            "rc_verification": rc_ver_res.model_dump(),
            "duplicate_detection": dup_res.model_dump(),
            "policy_validation": pol_res.model_dump(),
            "ml_predictions": ml_res
        }

        agent_res = run_multi_agent_investigation(evidence_dict)

        # 9. Compute Demonstration Risk Score
        risk_res = calculate_demonstration_risk_score(evidence_dict)

        # 10. Persist VerificationReport
        report = VerificationReport(
            claim_id=claim_id,
            ocr_extracted_data=rc_extracted,
            rc_verification_status=rc_ver_res.overall_status,
            rc_verification_details=rc_ver_res.model_dump(),
            policy_validation_status=pol_res.status,
            policy_validation_details=pol_res.model_dump(),
            ml_prediction_results=ml_res,
            fraud_reasoning_summary=agent_res.fraud_reasoning.model_dump(),
            senior_review_summary=agent_res.senior_review.model_dump(),
            demonstration_risk_score=risk_res.final_score,
            risk_category=risk_res.risk_category,
            score_breakdown=[item.model_dump() for item in risk_res.score_breakdown],
            final_recommendation=agent_res.senior_review.final_recommendation
        )
        db.add(report)
        db.commit()

        rc_dump = rc_ver_res.model_dump()
        rc_dump["status"] = rc_ver_res.overall_status

        dup_dump = dup_res.model_dump()
        dup_dump["category"] = dup_res.highest_match_category

        risk_dump = risk_res.model_dump()
        risk_dump["overall_risk_score"] = risk_res.final_score
        risk_dump["risk_level"] = risk_res.risk_category

        return {
            "status": "success",
            "claim_id": claim_id,
            "claim_data": new_claim.to_dict(),
            "rc_extracted": rc_extracted,
            "rc_verification": rc_dump,
            "duplicate_detection": dup_dump,
            "policy_validation": pol_res.model_dump(),
            "ml_predictions": ml_res,
            "ml_prediction": ml_res,
            "agents": agent_res.model_dump(),
            "fraud_reasoning": agent_res.fraud_reasoning.model_dump(),
            "senior_review": agent_res.senior_review.model_dump(),
            "risk_assessment": risk_dump
        }

    except Exception as e:
        db.rollback()
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Claim submission and investigation failed: {str(e)}")

@router.get("/report-pdf/{claim_id}")
def download_pdf_report(claim_id: str, db: Session = Depends(get_db)):
    """
    Generate and stream an academic demonstration PDF investigation report
    for any completed claim investigation.
    """
    claim = db.query(NewClaim).filter(NewClaim.claim_id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail=f"Claim '{claim_id}' not found.")

    report = db.query(VerificationReport).filter(VerificationReport.claim_id == claim_id).first()
    if not report:
        raise HTTPException(status_code=404, detail=f"No verification report generated for claim '{claim_id}'.")

    # Reconstruct investigation payload for PDF generator
    investigation_payload = {
        "claim": claim.to_dict(),
        "rc_extracted": report.ocr_extracted_data or {},
        "rc_verification": report.rc_verification_details or {},
        "duplicate_detection": {
            "highest_match_category": "NO_MATCH_FOUND",
            "summary": "No duplicate records flagged."
        },
        "policy_validation": report.policy_validation_details or {},
        "ml_predictions": report.ml_prediction_results or {},
        "agents": {
            "fraud_reasoning": report.fraud_reasoning_summary or {},
            "senior_review": report.senior_review_summary or {}
        },
        "risk_assessment": {
            "final_score": report.demonstration_risk_score,
            "risk_category": report.risk_category,
            "score_breakdown": report.score_breakdown or [],
            "recommended_action": report.final_recommendation
        }
    }

    # Fetch any duplicate records
    dup_records = db.query(DuplicateClaimResult).filter(DuplicateClaimResult.claim_id == claim_id).all()
    if dup_records:
        investigation_payload["duplicate_detection"]["highest_match_category"] = dup_records[0].match_category
        investigation_payload["duplicate_detection"]["summary"] = dup_records[0].match_reason

    pdf_bytes = generate_investigation_pdf_report(investigation_payload)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=FraudFusion_Investigation_{claim_id}.pdf"
        }
    )

@router.post("/reset-demo")
def reset_demonstration_endpoint(db: Session = Depends(get_db)):
    """
    Clears newly submitted test claims, duplicate results, and verification dossiers
    while preserving seeded historical records. Ideal for resetting before faculty demonstrations.
    """
    try:
        d1 = db.query(DuplicateClaimResult).delete()
        d2 = db.query(VerificationReport).delete()
        d3 = db.query(NewClaim).delete()
        db.commit()
        return {
            "status": "SUCCESS",
            "message": "Demonstration database reset successfully. Historical claims preserved.",
            "deleted_test_claims": d3,
            "deleted_duplicate_results": d1,
            "deleted_verification_reports": d2
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database reset failure: {str(e)}")
