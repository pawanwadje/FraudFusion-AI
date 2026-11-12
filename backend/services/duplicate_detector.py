from datetime import date
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_
from backend.models.db_models import HistoricalClaim, NewClaim
from backend.models.schemas import DuplicateMatchDetail, DuplicateDetectionResult
from backend.services.ocr_service import normalize_indian_reg_number
from backend.services.policy_validator import parse_date_obj

def detect_duplicates(claim_data: Dict[str, Any], db: Session) -> DuplicateDetectionResult:
    """
    PostgreSQL-backed Duplicate Claim Detection Engine:
    Cross-checks incoming claim details across historical_claims and new_claims.
    Strictly differentiates between:
    - EXACT_DUPLICATE: Identical claim or document hash submitted again.
    - POTENTIAL_DUPLICATE: Suspiciously similar claim profile, near dates, or shop collusion.
    - REPEATED_CLAIM: Same vehicle involved in an earlier, distinct accident date.
    - NO_MATCH_FOUND: Clean record with no matches.
    """
    raw_reg = claim_data.get("registration_number", "")
    norm_reg = normalize_indian_reg_number(raw_reg)
    policy_num = (claim_data.get("policy_number") or "").strip()
    accident_dt = parse_date_obj(claim_data.get("accident_date"))
    claim_amt = float(claim_data.get("claim_amount", 0.0))
    doc_hash = (claim_data.get("rc_document_hash") or "").strip()
    repair_shop = (claim_data.get("repair_shop_name") or "").strip().lower()
    claim_category = (claim_data.get("claim_category") or "").strip().lower()

    matches: List[DuplicateMatchDetail] = []

    # 1. Query candidate records from historical_claims
    query_filters = []
    if norm_reg:
        query_filters.append(HistoricalClaim.registration_number == norm_reg)
    if policy_num:
        query_filters.append(HistoricalClaim.policy_number == policy_num)
    if doc_hash:
        query_filters.append(HistoricalClaim.document_hash == doc_hash)
        
    hist_candidates: List[HistoricalClaim] = []
    if query_filters:
        hist_candidates = db.query(HistoricalClaim).filter(or_(*query_filters)).all()

    # Query candidate records from new_claims (excluding current claim_id if updating)
    current_claim_id = claim_data.get("claim_id")
    new_query_filters = []
    if norm_reg:
        new_query_filters.append(NewClaim.registration_number == norm_reg)
    if policy_num:
        new_query_filters.append(NewClaim.policy_number == policy_num)
    if doc_hash:
        new_query_filters.append(NewClaim.rc_document_hash == doc_hash)

    new_candidates: List[NewClaim] = []
    if new_query_filters:
        q = db.query(NewClaim).filter(or_(*new_query_filters))
        if current_claim_id:
            q = q.filter(NewClaim.claim_id != current_claim_id)
        new_candidates = q.all()

    all_candidates = [(c, True) for c in hist_candidates] + [(c, False) for c in new_candidates]

    for cand, is_hist in all_candidates:
        c_reg = cand.registration_number
        c_policy = cand.policy_number
        c_acc_dt = cand.accident_date
        c_amt = float(cand.claim_amount)
        c_hash = cand.document_hash if is_hist else cand.rc_document_hash
        c_shop = (cand.repair_shop_name or "").lower()
        c_cat = (cand.claim_category or "").lower()

        matching_fields = []
        if norm_reg and c_reg == norm_reg:
            matching_fields.append("registration_number")
        if policy_num and c_policy == policy_num:
            matching_fields.append("policy_number")
        if accident_dt and c_acc_dt and accident_dt == c_acc_dt:
            matching_fields.append("accident_date")
        if claim_amt > 0 and abs(claim_amt - c_amt) <= (claim_amt * 0.05):
            matching_fields.append("claim_amount")
        if doc_hash and c_hash and doc_hash == c_hash:
            matching_fields.append("rc_document_hash")
        if repair_shop and c_shop and repair_shop == c_shop:
            matching_fields.append("repair_shop_name")
        if claim_category and c_cat and claim_category == c_cat:
            matching_fields.append("claim_category")

        # Determine Category & Similarity
        # Case 1: EXACT DUPLICATE
        if (doc_hash and c_hash and doc_hash == c_hash) or (
            "registration_number" in matching_fields and
            "accident_date" in matching_fields and
            ("policy_number" in matching_fields or "claim_amount" in matching_fields)
        ):
            category = "EXACT_DUPLICATE"
            sim = 1.0 if (doc_hash and c_hash and doc_hash == c_hash) else 0.95
            reason = (
                f"Identical claim detected: Vehicle {c_reg} already filed a claim on accident date "
                f"{c_acc_dt.isoformat() if c_acc_dt else 'N/A'} for amount ₹{c_amt:,.2f} (Matched: {', '.join(matching_fields)})."
            )

        # Case 2: POTENTIAL DUPLICATE
        elif (
            ("registration_number" in matching_fields and accident_dt and c_acc_dt and abs((accident_dt - c_acc_dt).days) <= 7) or
            ("policy_number" in matching_fields and "accident_date" in matching_fields) or
            ("accident_date" in matching_fields and "repair_shop_name" in matching_fields and "claim_amount" in matching_fields)
        ):
            category = "POTENTIAL_DUPLICATE"
            sim = 0.80
            days_diff = abs((accident_dt - c_acc_dt).days) if (accident_dt and c_acc_dt) else 0
            reason = (
                f"Suspiciously close claim detected ({days_diff} days apart) with matching "
                f"{', '.join(matching_fields)}."
            )

        # Case 3: REPEATED CLAIM (Same vehicle, clearly distinct accident date)
        elif "registration_number" in matching_fields:
            category = "REPEATED_CLAIM"
            sim = 0.50
            days_diff = abs((accident_dt - c_acc_dt).days) if (accident_dt and c_acc_dt) else "different"
            reason = (
                f"Repeat claim history: Vehicle {c_reg} previously submitted claim {cand.claim_id} "
                f"on {c_acc_dt.isoformat() if c_acc_dt else 'earlier date'} ({days_diff} days difference). Legitimate distinct accident history."
            )

        else:
            category = "POTENTIAL_DUPLICATE"
            sim = 0.40
            reason = f"Partial profile correlation on {', '.join(matching_fields)}."

        matches.append(DuplicateMatchDetail(
            matched_claim_id=cand.claim_id,
            is_historical=is_hist,
            match_category=category,
            similarity_score=sim,
            matching_fields=matching_fields,
            match_reason=reason,
            matched_claim_summary={
                "claim_id": cand.claim_id,
                "policy_number": c_policy,
                "registration_number": c_reg,
                "accident_date": c_acc_dt.isoformat() if c_acc_dt else None,
                "claim_amount": c_amt,
                "repair_shop_name": cand.repair_shop_name,
                "claim_category": cand.claim_category
            }
        ))

    # Rank matches by severity and similarity score
    severity_rank = {"EXACT_DUPLICATE": 3, "POTENTIAL_DUPLICATE": 2, "REPEATED_CLAIM": 1, "NO_MATCH_FOUND": 0}
    matches.sort(key=lambda m: (severity_rank.get(m.match_category, 0), m.similarity_score), reverse=True)

    if not matches:
        return DuplicateDetectionResult(
            has_duplicate=False,
            highest_match_category="NO_MATCH_FOUND",
            highest_similarity_score=0.0,
            matches_count=0,
            matches=[],
            summary="No duplicate or repeat claim records found in the database."
        )

    top_match = matches[0]
    has_dup = (top_match.match_category in ["EXACT_DUPLICATE", "POTENTIAL_DUPLICATE"])

    summary = (
        f"Duplicate Detection found {len(matches)} match(es). "
        f"Top result: {top_match.match_category} (Claim ID: {top_match.matched_claim_id}, Similarity: {int(top_match.similarity_score*100)}%)."
    )

    return DuplicateDetectionResult(
        has_duplicate=has_dup,
        highest_match_category=top_match.match_category,
        highest_similarity_score=top_match.similarity_score,
        matches_count=len(matches),
        matches=matches[:5],  # Top 5 most relevant matches
        summary=summary
    )

