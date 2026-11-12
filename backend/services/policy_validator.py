from datetime import datetime, date
from typing import Optional, Union, Dict, Any
from backend.services.ocr_service import parse_date_to_iso
from backend.models.schemas import PolicyValidationResult

def parse_date_obj(d: Optional[Union[str, date]]) -> Optional[date]:
    """Convert string or date object into date."""
    if not d:
        return None
    if isinstance(d, date) and not isinstance(d, datetime):
        return d
    if isinstance(d, datetime):
        return d.date()
    iso = parse_date_to_iso(str(d))
    if iso:
        try:
            return datetime.strptime(iso, "%Y-%m-%d").date()
        except ValueError:
            return None
    return None

def validate_insurance_policy(
    policy_start_date: Optional[Union[str, date]],
    policy_expiry_date: Optional[Union[str, date]],
    accident_date: Optional[Union[str, date]]
) -> PolicyValidationResult:
    """
    Deterministic Rule-Based Policy Coverage Validator:
    Verifies whether the loss occurred within the active contractual coverage window.
    """
    p_start = parse_date_obj(policy_start_date)
    p_expiry = parse_date_obj(policy_expiry_date)
    p_accident = parse_date_obj(accident_date)

    if not p_start or not p_expiry or not p_accident:
        missing = []
        if not p_start: missing.append("policy start date")
        if not p_expiry: missing.append("policy expiry date")
        if not p_accident: missing.append("accident date")
        return PolicyValidationResult(
            status="INSUFFICIENT_DATA",
            is_valid=False,
            policy_start_date=p_start.isoformat() if p_start else None,
            policy_expiry_date=p_expiry.isoformat() if p_expiry else None,
            accident_date=p_accident.isoformat() if p_accident else None,
            explanation=f"Cannot validate policy coverage: Missing or invalid {', '.join(missing)}."
        )

    if p_start > p_expiry:
        return PolicyValidationResult(
            status="INSUFFICIENT_DATA",
            is_valid=False,
            policy_start_date=p_start.isoformat(),
            policy_expiry_date=p_expiry.isoformat(),
            accident_date=p_accident.isoformat(),
            explanation="Invalid policy coverage window: Policy start date occurs after expiry date."
        )

    # 1. Accident prior to inception
    if p_accident < p_start:
        days_before = (p_start - p_accident).days
        return PolicyValidationResult(
            status="POLICY_NOT_STARTED",
            is_valid=False,
            policy_start_date=p_start.isoformat(),
            policy_expiry_date=p_expiry.isoformat(),
            accident_date=p_accident.isoformat(),
            days_difference=days_before,
            explanation=(
                f"Policy was not in effect: Accident occurred on {p_accident.isoformat()}, "
                f"{days_before} day(s) before policy inception on {p_start.isoformat()}."
            )
        )

    # 2. Accident after expiry
    if p_accident > p_expiry:
        days_after = (p_accident - p_expiry).days
        return PolicyValidationResult(
            status="POLICY_EXPIRED",
            is_valid=False,
            policy_start_date=p_start.isoformat(),
            policy_expiry_date=p_expiry.isoformat(),
            accident_date=p_accident.isoformat(),
            days_difference=days_after,
            explanation=(
                f"Policy expired: Accident occurred on {p_accident.isoformat()}, "
                f"{days_after} day(s) after coverage lapsed on {p_expiry.isoformat()}."
            )
        )

    # 3. Active coverage window
    days_from_start = (p_accident - p_start).days
    days_to_expiry = (p_expiry - p_accident).days
    inceptional_flag = (days_from_start <= 7)
    pre_expiry_flag = (days_to_expiry <= 7)

    notices = []
    if inceptional_flag:
        notices.append(f"Inceptional risk flag: Accident occurred within {days_from_start} day(s) of policy inception.")
    if pre_expiry_flag:
        notices.append(f"Pre-expiry risk flag: Accident occurred within {days_to_expiry} day(s) of policy expiry.")

    notice_text = (" (" + "; ".join(notices) + ")") if notices else ""

    return PolicyValidationResult(
        status="POLICY_ACTIVE",
        is_valid=True,
        policy_start_date=p_start.isoformat(),
        policy_expiry_date=p_expiry.isoformat(),
        accident_date=p_accident.isoformat(),
        days_difference=days_from_start,
        inceptional_flag=inceptional_flag,
        pre_expiry_flag=pre_expiry_flag,
        explanation=f"Policy active and valid on accident date {p_accident.isoformat()}{notice_text}."
    )

