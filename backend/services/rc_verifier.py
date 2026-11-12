import re
from difflib import SequenceMatcher
from typing import Dict, Any, Tuple, Optional, List
from backend.services.ocr_service import normalize_indian_reg_number
from backend.models.schemas import FieldComparisonDetail, RCVerificationResult

HONORIFICS_REGEX = r'^(SHRI|SMT|MR|MRS|MS|DR|COL|CAPT|LATE)\.?\s+'

CLASS_MAPPINGS = {
    "sedan": "lmv",
    "hatchback": "lmv",
    "suv": "lmv",
    "motor car": "lmv",
    "motor car (lmv)": "lmv",
    "lmv": "lmv",
    "car": "lmv",
    "two wheeler": "2w",
    "motor cycle": "2w",
    "scooter": "2w",
    "commercial": "commercial",
    "goods vehicle": "commercial"
}

def clean_name(name: Optional[str]) -> str:
    """Strip honorifics, extra whitespace, and punctuation from Indian names."""
    if not name:
        return ""
    cleaned = re.sub(r'[^A-Za-z\s]', ' ', name).upper()
    cleaned = re.sub(HONORIFICS_REGEX, '', cleaned, flags=re.IGNORECASE)
    return " ".join(cleaned.split())

def compare_owner_names(claim_name: Optional[str], rc_name: Optional[str]) -> Tuple[float, str, str]:
    """
    Compares Indian owner names handling:
    - Order inversion (e.g., 'KUMAR RAJESH' vs 'RAJESH KUMAR')
    - Initials (e.g., 'R KUMAR' vs 'RAJESH KUMAR')
    - Fuzzy character variations (Levenshtein / SequenceMatcher)
    Returns: (similarity_score, status, explanation)
    """
    c_clean = clean_name(claim_name)
    r_clean = clean_name(rc_name)

    if not c_clean and not r_clean:
        return 0.0, "MISSING_IN_BOTH", "Owner name missing in both claim and RC."
    if not c_clean:
        return 0.0, "MISSING_IN_CLAIM", "Owner name missing in claim form."
    if not r_clean:
        return 0.0, "MISSING_IN_RC", "Owner name unreadable or missing from RC document."

    # Exact normalized match
    if c_clean == r_clean:
        return 1.0, "MATCH", "Exact name match."

    c_tokens = c_clean.split()
    r_tokens = r_clean.split()

    # Inverted token order match (e.g. Rajesh Kumar vs Kumar Rajesh)
    if set(c_tokens) == set(r_tokens):
        return 1.0, "MATCH", "Exact name match (name component order inverted)."

    # Initials check (e.g., R Kumar vs Rajesh Kumar)
    if len(c_tokens) == len(r_tokens) and len(c_tokens) >= 2:
        initial_match = True
        for ct, rt in zip(c_tokens, r_tokens):
            if ct == rt:
                continue
            if (len(ct) == 1 and rt.startswith(ct)) or (len(rt) == 1 and ct.startswith(rt)):
                continue
            initial_match = False
            break
        if initial_match:
            return 0.90, "MATCH", "Consistent match with abbreviated initial."

    # Fuzzy SequenceMatcher ratio
    ratio = SequenceMatcher(None, c_clean, r_clean).ratio()
    if ratio >= 0.88:
        return round(ratio, 2), "PARTIAL_MATCH", f"Close spelling similarity ({int(ratio*100)}%). Likely minor OCR or typographical variation."
    elif ratio >= 0.65:
        return round(ratio, 2), "PARTIAL_MATCH", f"Moderate similarity ({int(ratio*100)}%). Requires manual verification of identity."
    else:
        return round(ratio, 2), "MISMATCH", f"Significant name discrepancy ({int(ratio*100)}% similarity). Claimed owner does not match RC owner."

def compare_registration_numbers(claim_reg: Optional[str], rc_reg: Optional[str]) -> Tuple[float, str, str]:
    """Compare normalized Indian vehicle registration numbers."""
    c_norm = normalize_indian_reg_number(claim_reg or "")
    r_norm = normalize_indian_reg_number(rc_reg or "")

    if not c_norm and not r_norm:
        return 0.0, "MISSING_IN_BOTH", "Registration number missing in both claim and RC."
    if not c_norm:
        return 0.0, "MISSING_IN_CLAIM", "Registration number missing in claim form."
    if not r_norm:
        return 0.0, "MISSING_IN_RC", "Registration number unreadable or missing from RC document."

    if c_norm == r_norm:
        return 1.0, "MATCH", f"Registration number exact match ({c_norm})."

    # Check for near-match / 1-character typo
    ratio = SequenceMatcher(None, c_norm, r_norm).ratio()
    if ratio >= 0.85:
        return round(ratio, 2), "PARTIAL_MATCH", f"High similarity ({int(ratio*100)}%), potential single-character OCR transposition."
    else:
        return round(ratio, 2), "MISMATCH", f"Registration mismatch: Claimed '{c_norm}' vs RC '{r_norm}'."

def clean_make_model_string(val: Optional[str]) -> str:
    """Normalize vehicle make/model strings."""
    if not val:
        return ""
    cleaned = re.sub(r'[^A-Za-z0-9\s]', ' ', val).lower()
    # Remove common corporate suffixes
    cleaned = re.sub(r'\b(motors|motor|india|ltd|limited|pvt|corporation)\b', '', cleaned)
    return " ".join(cleaned.split())

def compare_vehicle_make(claim_make: Optional[str], rc_make: Optional[str]) -> Tuple[float, str, str]:
    """Compare vehicle manufacturer / make."""
    c_clean = clean_make_model_string(claim_make)
    r_clean = clean_make_model_string(rc_make)

    if not c_clean or not r_clean:
        missing = "claim" if not c_clean else "RC"
        return 0.0, f"MISSING_IN_{missing.upper()}", f"Vehicle make missing in {missing}."

    if c_clean == r_clean or c_clean in r_clean or r_clean in c_clean:
        return 1.0, "MATCH", f"Vehicle manufacturer matched ({claim_make})."

    ratio = SequenceMatcher(None, c_clean, r_clean).ratio()
    if ratio >= 0.80:
        return round(ratio, 2), "PARTIAL_MATCH", f"Close make match ({int(ratio*100)}%)."
    return round(ratio, 2), "MISMATCH", f"Manufacturer mismatch: '{claim_make}' vs '{rc_make}'."

def compare_vehicle_model(claim_model: Optional[str], rc_model: Optional[str]) -> Tuple[float, str, str]:
    """Compare vehicle model."""
    c_clean = clean_make_model_string(claim_model)
    r_clean = clean_make_model_string(rc_model)

    if not c_clean or not r_clean:
        missing = "claim" if not c_clean else "RC"
        return 0.0, f"MISSING_IN_{missing.upper()}", f"Vehicle model missing in {missing}."

    if c_clean == r_clean or c_clean in r_clean or r_clean in c_clean:
        return 1.0, "MATCH", f"Vehicle model matched ({claim_model})."

    ratio = SequenceMatcher(None, c_clean, r_clean).ratio()
    if ratio >= 0.75:
        return round(ratio, 2), "PARTIAL_MATCH", f"Model variant similarity ({int(ratio*100)}%)."
    return round(ratio, 2), "MISMATCH", f"Model mismatch: '{claim_model}' vs '{rc_model}'."

def compare_fuel_type(claim_fuel: Optional[str], rc_fuel: Optional[str]) -> Tuple[float, str, str]:
    """Compare vehicle fuel type."""
    c_f = (claim_fuel or "").strip().upper()
    r_f = (rc_fuel or "").strip().upper()

    if not c_f or not r_f:
        missing = "claim" if not c_f else "RC"
        return 0.0, f"MISSING_IN_{missing.upper()}", f"Fuel type missing in {missing}."

    if c_f == r_f:
        return 1.0, "MATCH", f"Fuel type matched ({c_f})."
    return 0.0, "MISMATCH", f"Fuel type mismatch: Claimed '{c_f}' vs RC '{r_f}'."

def compare_vehicle_class(claim_class: Optional[str], rc_class: Optional[str]) -> Tuple[float, str, str]:
    """Compare vehicle class category."""
    c_raw = (claim_class or "").strip().lower()
    r_raw = (rc_class or "").strip().lower()

    if not c_raw or not r_raw:
        missing = "claim" if not c_raw else "RC"
        return 0.0, f"MISSING_IN_{missing.upper()}", f"Vehicle class missing in {missing}."

    c_norm = CLASS_MAPPINGS.get(c_raw, c_raw)
    r_norm = CLASS_MAPPINGS.get(r_raw, r_raw)

    if c_norm == r_norm or c_raw in r_raw or r_raw in c_raw:
        return 1.0, "MATCH", f"Vehicle class consistent ({claim_class} / {rc_class})."
    return 0.5, "PARTIAL_MATCH", f"Class comparison notice: Claimed '{claim_class}' vs RC '{rc_class}'."

def verify_claim_against_rc(claim_data: Dict[str, Any], rc_data: Dict[str, Any]) -> RCVerificationResult:
    """
    Core Deterministic RC Verification Agent:
    Compares claim form inputs against extracted RC document metadata.
    Enforces deterministic matching, identifies discrepancies, and computes overall verification status.
    """
    comparisons: Dict[str, FieldComparisonDetail] = {}
    matching_fields: List[str] = []
    mismatching_fields: List[str] = []
    missing_fields: List[str] = []

    # 1. Registration Number (Critical)
    reg_sim, reg_status, reg_exp = compare_registration_numbers(
        claim_data.get("registration_number"),
        rc_data.get("registration_number")
    )
    comparisons["registration_number"] = FieldComparisonDetail(
        field_name="Registration Number",
        claim_value=claim_data.get("registration_number"),
        rc_value=rc_data.get("registration_number"),
        status=reg_status,
        similarity=reg_sim,
        explanation=reg_exp
    )

    # 2. Owner Name (Critical)
    owner_sim, owner_status, owner_exp = compare_owner_names(
        claim_data.get("owner_name"),
        rc_data.get("owner_name")
    )
    comparisons["owner_name"] = FieldComparisonDetail(
        field_name="Owner Name",
        claim_value=claim_data.get("owner_name"),
        rc_value=rc_data.get("owner_name"),
        status=owner_status,
        similarity=owner_sim,
        explanation=owner_exp
    )

    # 3. Vehicle Make
    make_sim, make_status, make_exp = compare_vehicle_make(
        claim_data.get("vehicle_make") or claim_data.get("Make"),
        rc_data.get("vehicle_make")
    )
    comparisons["vehicle_make"] = FieldComparisonDetail(
        field_name="Vehicle Manufacturer",
        claim_value=claim_data.get("vehicle_make") or claim_data.get("Make"),
        rc_value=rc_data.get("vehicle_make"),
        status=make_status,
        similarity=make_sim,
        explanation=make_exp
    )

    # 4. Vehicle Model
    model_sim, model_status, model_exp = compare_vehicle_model(
        claim_data.get("vehicle_model") or claim_data.get("Model"),
        rc_data.get("vehicle_model")
    )
    comparisons["vehicle_model"] = FieldComparisonDetail(
        field_name="Vehicle Model",
        claim_value=claim_data.get("vehicle_model") or claim_data.get("Model"),
        rc_value=rc_data.get("vehicle_model"),
        status=model_status,
        similarity=model_sim,
        explanation=model_exp
    )

    # 5. Fuel Type
    fuel_sim, fuel_status, fuel_exp = compare_fuel_type(
        claim_data.get("fuel_type"),
        rc_data.get("fuel_type")
    )
    comparisons["fuel_type"] = FieldComparisonDetail(
        field_name="Fuel Type",
        claim_value=claim_data.get("fuel_type"),
        rc_value=rc_data.get("fuel_type"),
        status=fuel_status,
        similarity=fuel_sim,
        explanation=fuel_exp
    )

    # 6. Vehicle Class
    class_sim, class_status, class_exp = compare_vehicle_class(
        claim_data.get("vehicle_class") or claim_data.get("VehicleCategory"),
        rc_data.get("vehicle_class")
    )
    comparisons["vehicle_class"] = FieldComparisonDetail(
        field_name="Vehicle Class",
        claim_value=claim_data.get("vehicle_class") or claim_data.get("VehicleCategory"),
        rc_value=rc_data.get("vehicle_class"),
        status=class_status,
        similarity=class_sim,
        explanation=class_exp
    )

    # Compile lists
    total_score = 0.0
    field_weights = {
        "registration_number": 35.0,
        "owner_name": 30.0,
        "vehicle_make": 15.0,
        "vehicle_model": 10.0,
        "fuel_type": 5.0,
        "vehicle_class": 5.0
    }

    for f_key, comp in comparisons.items():
        if comp.status == "MATCH":
            matching_fields.append(comp.field_name)
            total_score += field_weights.get(f_key, 0.0)
        elif comp.status == "PARTIAL_MATCH":
            matching_fields.append(f"{comp.field_name} (Partial)")
            total_score += field_weights.get(f_key, 0.0) * comp.similarity
        elif comp.status == "MISMATCH":
            mismatching_fields.append(comp.field_name)
        elif comp.status.startswith("MISSING"):
            missing_fields.append(comp.field_name)

    match_score = float(round(total_score, 1))

    # Overall Status Determination
    ocr_confidence = rc_data.get("overall_confidence", 1.0)

    if not claim_data.get("registration_number") or not rc_data.get("registration_number"):
        overall_status = "INSUFFICIENT_DATA"
        recommendation = "Reject automated processing: Missing vehicle registration number on claim or RC document."
        summary = "Insufficient data to establish vehicle consistency."
    elif reg_status == "MISMATCH":
        overall_status = "MISMATCH_FOUND"
        recommendation = "Flag for investigation: Vehicle registration number on RC does not match the claim record."
        summary = f"Critical discrepancy: Registration number mismatch ({comparisons['registration_number'].explanation})."
    elif owner_status == "MISMATCH":
        overall_status = "MISMATCH_FOUND"
        recommendation = "Flag for investigation: Registered vehicle owner differs significantly from the claimant."
        summary = f"Discrepancy: Registered owner mismatch ({comparisons['owner_name'].explanation})."
    elif len(mismatching_fields) >= 2:
        overall_status = "MISMATCH_FOUND"
        recommendation = "Flag for manual adjuster review: Multiple vehicle attribute mismatches identified."
        summary = f"Multiple mismatches identified: {', '.join(mismatching_fields)}."
    elif ocr_confidence < 0.50 or rc_data.get("is_manual_review_needed", False):
        overall_status = "MANUAL_REVIEW_REQUIRED"
        recommendation = "Route to adjuster: Low OCR confidence or degraded document quality."
        summary = "Document text quality is degraded. Manual inspector review recommended."
    elif owner_status == "PARTIAL_MATCH" or any("Partial" in f for f in matching_fields):
        overall_status = "PARTIALLY_MATCHED"
        recommendation = "Acceptable with notice: Minor spelling or name formatting variance detected."
        summary = f"Core identifiers verified with minor formatting variances ({', '.join(matching_fields)})."
    else:
        overall_status = "MATCHED"
        recommendation = "Proceed: RC document data is fully consistent with the submitted insurance claim."
        summary = "All major vehicle identifiers match the claim form."

    return RCVerificationResult(
        overall_status=overall_status,
        match_score=match_score,
        field_comparisons=comparisons,
        matching_fields=matching_fields,
        mismatching_fields=mismatching_fields,
        missing_fields=missing_fields,
        discrepancies_summary=summary,
        recommendation=recommendation
    )

