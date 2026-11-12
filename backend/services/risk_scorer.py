import os
import json
import logging
from typing import Dict, Any, List, Tuple
from backend.models.schemas import RiskAssessmentResult, RiskIndicatorItem

logger = logging.getLogger("fraudfusion.risk")

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "risk_weights.json")

def load_risk_config() -> Dict[str, Any]:
    """Load configurable weights and scoring parameters from risk_weights.json."""
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading risk_weights.json: {str(e)}; using default fallback matrix.")
    
    # Safe defaults if file is missing
    return {
        "version": "1.0.0",
        "label": "Demonstration Investigation Risk Score – Not a Fraud Probability",
        "base_weights": {
            "exact_duplicate_claim": 35.0,
            "rc_registration_mismatch": 30.0,
            "policy_inactive": 25.0,
            "multiple_rc_mismatches": 20.0,
            "potential_duplicate_similarity": 15.0,
            "ml_high_confidence_fraud": 20.0,
            "ml_moderate_fraud_risk": 10.0,
            "inceptional_or_pre_expiry_flag": 10.0,
            "rc_partial_match": 10.0,
            "missing_critical_information": 5.0
        },
        "caps": {
            "duplicate_group_cap": 35.0,
            "rc_verification_group_cap": 35.0,
            "policy_group_cap": 25.0,
            "ml_group_cap": 20.0,
            "overall_score_cap": 100.0
        },
        "risk_bands": {
            "LOW": {"min": 0.0, "max": 24.99},
            "MEDIUM": {"min": 25.0, "max": 49.99},
            "HIGH": {"min": 50.0, "max": 100.0}
        }
    }

def calculate_demonstration_risk_score(evidence: Dict[str, Any]) -> RiskAssessmentResult:
    """
    Pure Python Mathematical Risk Assessment Engine:
    Calculates a transparent demonstration investigation risk score based on
    strictly deterministic evidence from all investigation modules.
    
    Adheres strictly to Section 13 and Section 22.6:
    - Never uses an LLM to calculate or modify numerical scores.
    - Applies group caps to prevent double-counting overlapping evidence.
    - Records raw total, applied caps, and final score capped at 100.
    """
    config = load_risk_config()
    weights = config.get("base_weights", {})
    caps = config.get("caps", {})
    version = config.get("version", "1.0.0")

    dup = evidence.get("duplicate_detection", {})
    rc = evidence.get("rc_verification", {})
    pol = evidence.get("policy_validation", {})
    ml = evidence.get("ml_predictions", {})

    items: List[RiskIndicatorItem] = []
    applied_caps: List[str] = []

    # -------------------------------------------------------------
    # Group 1: Duplicate Claim Evidence (Cap: 35.0)
    # -------------------------------------------------------------
    dup_cat = dup.get("highest_match_category", "NO_MATCH_FOUND")
    dup_raw_points = 0.0

    if dup_cat == "EXACT_DUPLICATE":
        w = weights.get("exact_duplicate_claim", 35.0)
        dup_raw_points += w
        items.append(RiskIndicatorItem(
            indicator="Exact Duplicate Claim",
            group="Duplicate Evidence",
            weight=w,
            applied_weight=w,
            reason="Cryptographic document hash or exact vehicle + accident date collision in database."
        ))
    elif dup_cat == "POTENTIAL_DUPLICATE":
        w = weights.get("potential_duplicate_similarity", 15.0)
        dup_raw_points += w
        items.append(RiskIndicatorItem(
            indicator="Potential Duplicate Similarity",
            group="Duplicate Evidence",
            weight=w,
            applied_weight=w,
            reason="Suspicious temporal proximity (<=7 days) or matching repair shop & claim profile."
        ))
    elif dup_cat == "REPEATED_CLAIM":
        items.append(RiskIndicatorItem(
            indicator="Repeat Vehicle History (Legitimate Distinct Accident)",
            group="Duplicate Evidence",
            weight=0.0,
            applied_weight=0.0,
            reason="Prior claim history for the same vehicle on distinct accident date. No duplicate penalty applied."
        ))

    dup_cap = caps.get("duplicate_group_cap", 35.0)
    if dup_raw_points > dup_cap:
        applied_caps.append(f"Duplicate Evidence group capped at {dup_cap} (raw: {dup_raw_points}).")
        dup_final = dup_cap
    else:
        dup_final = dup_raw_points

    # -------------------------------------------------------------
    # Group 2: RC Verification Consistency (Cap: 35.0)
    # -------------------------------------------------------------
    rc_status = rc.get("overall_status", "")
    rc_mismatches = rc.get("mismatching_fields", [])
    rc_raw_points = 0.0

    has_reg_mismatch = any("Registration Number" in m for m in rc_mismatches)
    has_multiple_mismatches = len(rc_mismatches) >= 2

    if has_reg_mismatch:
        w = weights.get("rc_registration_mismatch", 30.0)
        rc_raw_points += w
        items.append(RiskIndicatorItem(
            indicator="RC Registration Number Mismatch",
            group="Document Verification",
            weight=w,
            applied_weight=w,
            reason="Vehicle registration number on RC does not match claim submission."
        ))

    if has_multiple_mismatches:
        w = weights.get("multiple_rc_mismatches", 20.0)
        rc_raw_points += w
        items.append(RiskIndicatorItem(
            indicator="Multiple RC Attribute Mismatches",
            group="Document Verification",
            weight=w,
            applied_weight=w,
            reason=f"Multiple vehicle discrepancies detected ({', '.join(rc_mismatches)})."
        ))
    elif rc_status == "MISMATCH_FOUND" and not has_reg_mismatch:
        # e.g. Owner name mismatch alone
        w = 20.0
        rc_raw_points += w
        items.append(RiskIndicatorItem(
            indicator="RC Registered Owner Mismatch",
            group="Document Verification",
            weight=w,
            applied_weight=w,
            reason="Claimant identity differs significantly from registered vehicle owner."
        ))
    elif rc_status == "PARTIALLY_MATCHED":
        w = weights.get("rc_partial_match", 10.0)
        rc_raw_points += w
        items.append(RiskIndicatorItem(
            indicator="RC Minor Discrepancy / Partial Match",
            group="Document Verification",
            weight=w,
            applied_weight=w,
            reason="Minor formatting or initial variance between claim and document."
        ))
    elif rc_status == "INSUFFICIENT_DATA":
        w = weights.get("missing_critical_information", 5.0)
        rc_raw_points += w
        items.append(RiskIndicatorItem(
            indicator="Missing RC Information",
            group="Document Verification",
            weight=w,
            applied_weight=w,
            reason="RC document lacks required vehicle identification fields."
        ))

    rc_cap = caps.get("rc_verification_group_cap", 35.0)
    if rc_raw_points > rc_cap:
        applied_caps.append(
            f"Anti-Overlap Rule: RC Verification group capped at {rc_cap} "
            f"(prevented double-counting registration + multiple mismatches, raw: {rc_raw_points})."
        )
        rc_final = rc_cap
    else:
        rc_final = rc_raw_points

    # -------------------------------------------------------------
    # Group 3: Policy Coverage & Timing (Cap: 25.0)
    # -------------------------------------------------------------
    pol_status = pol.get("status", "")
    pol_raw_points = 0.0

    if pol_status in ["POLICY_EXPIRED", "POLICY_NOT_STARTED"]:
        w = weights.get("policy_inactive", 25.0)
        pol_raw_points += w
        items.append(RiskIndicatorItem(
            indicator=f"Policy Inactive on Accident Date ({pol_status})",
            group="Policy Coverage",
            weight=w,
            applied_weight=w,
            reason=f"Loss occurred outside active contractual coverage window ({pol.get('explanation', '')})."
        ))
    elif pol_status == "POLICY_ACTIVE":
        if pol.get("inceptional_flag") or pol.get("pre_expiry_flag"):
            w = weights.get("inceptional_or_pre_expiry_flag", 10.0)
            pol_raw_points += w
            flag_type = "inception" if pol.get("inceptional_flag") else "expiration"
            items.append(RiskIndicatorItem(
                indicator=f"Policy Timing Risk ({flag_type.title()} Edge)",
                group="Policy Coverage",
                weight=w,
                applied_weight=w,
                reason=f"Accident occurred within 7 days of policy {flag_type}."
            ))
    elif pol_status == "INSUFFICIENT_DATA":
        w = weights.get("missing_critical_information", 5.0)
        pol_raw_points += w
        items.append(RiskIndicatorItem(
            indicator="Missing Policy Coverage Dates",
            group="Policy Coverage",
            weight=w,
            applied_weight=w,
            reason="Policy coverage start or expiry dates missing/unparseable."
        ))

    pol_cap = caps.get("policy_group_cap", 25.0)
    if pol_raw_points > pol_cap:
        applied_caps.append(f"Policy Coverage group capped at {pol_cap} (raw: {pol_raw_points}).")
        pol_final = pol_cap
    else:
        pol_final = pol_raw_points

    # -------------------------------------------------------------
    # Group 4: ML Stacking Ensemble Risk (Cap: 20.0)
    # -------------------------------------------------------------
    meta_prob = ml.get("ensemble", {}).get("raw_prob", 0.0)
    ml_raw_points = 0.0

    if meta_prob >= 0.65:
        w = weights.get("ml_high_confidence_fraud", 20.0)
        ml_raw_points += w
        items.append(RiskIndicatorItem(
            indicator=f"ML Stacking Ensemble High Fraud Risk ({int(meta_prob*100)}%)",
            group="Machine Learning",
            weight=w,
            applied_weight=w,
            reason=f"Meta-learner stacking ensemble produced elevated fraud probability ({int(meta_prob*100)}%)."
        ))
    elif meta_prob >= 0.50:
        w = weights.get("ml_moderate_fraud_risk", 10.0)
        ml_raw_points += w
        items.append(RiskIndicatorItem(
            indicator=f"ML Stacking Ensemble Moderate Fraud Risk ({int(meta_prob*100)}%)",
            group="Machine Learning",
            weight=w,
            applied_weight=w,
            reason=f"Meta-learner flagged moderate risk with conflicting base model votes ({int(meta_prob*100)}%)."
        ))

    ml_cap = caps.get("ml_group_cap", 20.0)
    if ml_raw_points > ml_cap:
        applied_caps.append(f"ML Risk group capped at {ml_cap} (raw: {ml_raw_points}).")
        ml_final = ml_cap
    else:
        ml_final = ml_raw_points

    # -------------------------------------------------------------
    # Composite Score & Final Capping
    # -------------------------------------------------------------
    raw_uncapped_total = dup_raw_points + rc_raw_points + pol_raw_points + ml_raw_points
    capped_subtotal = dup_final + rc_final + pol_final + ml_final
    overall_cap = caps.get("overall_score_cap", 100.0)

    if capped_subtotal > overall_cap:
        applied_caps.append(f"Overall investigation risk score capped at maximum {overall_cap} (subtotal: {capped_subtotal}).")
        final_score = overall_cap
    else:
        final_score = capped_subtotal

    final_score = float(round(final_score, 1))
    raw_uncapped_total = float(round(raw_uncapped_total, 1))

    # Categorization: 0-24 LOW, 25-49 MEDIUM, 50-100 HIGH
    if final_score >= 50.0:
        category = "HIGH"
        action = "High Risk Flagged: Comprehensive physical investigation and document forensics required prior to processing."
    elif final_score >= 25.0:
        category = "MEDIUM"
        action = "Moderate Risk: Route to claims adjuster for desk audit and verification of identified anomalies."
    else:
        category = "LOW"
        action = "Low Risk: Cleared for standard automated claims settlement."

    return RiskAssessmentResult(
        final_score=final_score,
        raw_score=raw_uncapped_total,
        risk_category=category,
        applied_caps=applied_caps,
        score_breakdown=items,
        weight_version=version,
        label=config.get("label", "Demonstration Investigation Risk Score – Not a Fraud Probability"),
        recommended_action=action
    )

