from typing import Dict, List, Optional, Any
from datetime import date
from pydantic import BaseModel, Field, model_validator

class RCOCRFieldDetail(BaseModel):
    value: Optional[str] = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    is_missing: bool = False

class RCExtractionResult(BaseModel):
    document_hash: str
    file_name: str
    file_type: str
    page_count: int = 1
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Target 12 Fields
    registration_number: Optional[str] = None
    owner_name: Optional[str] = None
    vehicle_make: Optional[str] = None
    vehicle_model: Optional[str] = None
    vehicle_class: Optional[str] = None
    fuel_type: Optional[str] = None
    registration_date: Optional[str] = None
    validity_date: Optional[str] = None
    vehicle_color: Optional[str] = None
    chassis_number_masked: Optional[str] = None
    engine_number_masked: Optional[str] = None
    hypothecation: Optional[str] = None
    
    # Internal unmasked (retained securely for exact hashing/matching, never exposed to client)
    chassis_number_raw: Optional[str] = None
    engine_number_raw: Optional[str] = None

    # Compatibility Aliases for UI & External Callers
    chassis_number: Optional[str] = None
    engine_number: Optional[str] = None
    sha256_hash: Optional[str] = None
    extracted_data: Optional[Dict[str, Any]] = None

    field_confidences: Dict[str, float] = {}
    missing_fields: List[str] = []
    raw_text_preview: str = ""
    is_manual_review_needed: bool = False

class FieldComparisonDetail(BaseModel):
    field_name: str
    claim_value: Optional[str] = None
    rc_value: Optional[str] = None
    status: str  # MATCH, PARTIAL_MATCH, MISMATCH, MISSING_IN_CLAIM, MISSING_IN_RC
    similarity: float = Field(default=0.0, ge=0.0, le=1.0)
    explanation: str

class RCVerificationResult(BaseModel):
    overall_status: str  # MATCHED, PARTIALLY_MATCHED, MISMATCH_FOUND, INSUFFICIENT_DATA, MANUAL_REVIEW_REQUIRED
    match_score: float = Field(default=0.0, ge=0.0, le=100.0)
    field_comparisons: Dict[str, FieldComparisonDetail] = {}
    matching_fields: List[str] = []
    mismatching_fields: List[str] = []
    missing_fields: List[str] = []
    discrepancies_summary: str
    recommendation: str
    disclaimer: str = (
        "Demonstration consistency check only. Findings do not constitute official government "
        "vehicle registration authentication or an insurance claim rejection decision."
    )

class RCVerificationRequest(BaseModel):
    claim_data: Dict[str, Any]
    rc_data: Optional[Dict[str, Any]] = None
    rc_extracted: Optional[Dict[str, Any]] = None

class DuplicateMatchDetail(BaseModel):
    matched_claim_id: str
    is_historical: bool = True
    match_category: str  # EXACT_DUPLICATE, POTENTIAL_DUPLICATE, REPEATED_CLAIM, NO_MATCH_FOUND
    similarity_score: float = Field(default=0.0, ge=0.0, le=1.0)
    matching_fields: List[str] = []
    match_reason: str
    matched_claim_summary: Dict[str, Any] = {}

class DuplicateDetectionResult(BaseModel):
    has_duplicate: bool = False
    highest_match_category: str = "NO_MATCH_FOUND"
    highest_similarity_score: float = 0.0
    matches_count: int = 0
    matches: List[DuplicateMatchDetail] = []
    summary: str

class PolicyValidationResult(BaseModel):
    status: str  # POLICY_ACTIVE, POLICY_NOT_STARTED, POLICY_EXPIRED, INSUFFICIENT_DATA
    is_valid: bool = False
    policy_start_date: Optional[str] = None
    policy_expiry_date: Optional[str] = None
    accident_date: Optional[str] = None
    days_difference: Optional[int] = None
    explanation: str
    inceptional_flag: bool = False
    pre_expiry_flag: bool = False

class PolicyValidationRequest(BaseModel):
    policy_start_date: str
    policy_expiry_date: str
    accident_date: str

class FraudReasoningResult(BaseModel):
    investigation_summary: str
    evidence_found: List[str] = []
    suspicious_indicators: List[str] = []
    missing_information: List[str] = []
    supporting_reasons: List[str] = []
    recommended_next_action: str
    is_fallback: bool = False

class SeniorReviewResult(BaseModel):
    review_status: str  # APPROVED_FOR_PROCESSING, REQUIRES_MANUAL_REVIEW, INSUFFICIENT_EVIDENCE, INVESTIGATION_FLAGGED
    observations: List[str] = []
    identified_contradictions: List[str] = []
    corrections: List[str] = []
    final_recommendation: str
    review_summary: str
    hallucination_flags: List[str] = []
    is_fallback: bool = False

class MultiAgentInvestigationResult(BaseModel):
    fraud_reasoning: FraudReasoningResult
    senior_review: SeniorReviewResult

class RiskIndicatorItem(BaseModel):
    indicator: str
    group: str
    weight: float
    applied_weight: float
    reason: str
    
    # UI Aliases
    indicator_name: Optional[str] = None
    evaluation_group: Optional[str] = None
    score_awarded: Optional[float] = None
    description: Optional[str] = None

    @model_validator(mode="after")
    def populate_indicator_aliases(self):
        if not self.indicator_name:
            self.indicator_name = self.indicator
        if not self.evaluation_group:
            self.evaluation_group = self.group
        if self.score_awarded is None:
            self.score_awarded = self.applied_weight
        if not self.description:
            self.description = self.reason
        return self

class RiskAssessmentResult(BaseModel):
    final_score: float = Field(default=0.0, ge=0.0, le=100.0)
    raw_score: float = Field(default=0.0)
    risk_category: str  # LOW, MEDIUM, HIGH
    applied_caps: List[str] = []
    caps_applied: List[str] = []
    score_breakdown: List[RiskIndicatorItem] = []
    weight_version: str = "1.0.0"
    label: str = "Demonstration Investigation Risk Score – Not a Fraud Probability"
    recommended_action: str
    overall_risk_score: Optional[float] = None
    risk_level: Optional[str] = None

    @model_validator(mode="after")
    def populate_risk_aliases(self):
        if not self.caps_applied and self.applied_caps:
            self.caps_applied = list(self.applied_caps)
        if self.overall_risk_score is None:
            self.overall_risk_score = self.final_score
        if not self.risk_level:
            self.risk_level = self.risk_category
        return self

class ClaimSubmissionRequest(BaseModel):
    policy_number: str
    registration_number: str
    owner_name: str
    vehicle_make: str
    vehicle_model: str
    vehicle_class: Optional[str] = "Motor Car (LMV)"
    fuel_type: Optional[str] = "Petrol"
    policy_start_date: str  # YYYY-MM-DD
    policy_expiry_date: str # YYYY-MM-DD
    accident_date: str      # YYYY-MM-DD
    claim_amount: float
    claim_category: str
    repair_shop_name: Optional[str] = None
    claim_description: Optional[str] = None
    rc_document_hash: Optional[str] = None
    
    # Raw 31 ML features (if user submitted from UI or preset)
    raw_ml_features: Optional[Dict[str, Any]] = None
