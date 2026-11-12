from datetime import datetime, date
from typing import Optional, Any, Dict, List
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Date, DateTime, Text, JSON, ForeignKey, Index
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.database import Base

class HistoricalClaim(Base):
    """
    Stores historical demonstration insurance claims for baseline comparisons,
    cross-referencing, and duplicate detection.
    """
    __tablename__ = "historical_claims"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(64), unique=True, index=True, nullable=False)
    policy_number = Column(String(64), index=True, nullable=False)
    registration_number = Column(String(32), index=True, nullable=False)
    owner_name = Column(String(128), nullable=False)
    accident_date = Column(Date, index=True, nullable=False)
    claim_amount = Column(Float, nullable=False)
    claim_category = Column(String(64), nullable=False)
    repair_shop_name = Column(String(128), nullable=True)
    claim_description = Column(Text, nullable=True)
    document_hash = Column(String(64), index=True, nullable=True)
    raw_ml_features = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        Index("ix_historical_reg_date", "registration_number", "accident_date"),
        Index("ix_historical_policy_amount", "policy_number", "claim_amount"),
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "claim_id": self.claim_id,
            "policy_number": self.policy_number,
            "registration_number": self.registration_number,
            "owner_name": self.owner_name,
            "accident_date": self.accident_date.isoformat() if self.accident_date else None,
            "claim_amount": self.claim_amount,
            "claim_category": self.claim_category,
            "repair_shop_name": self.repair_shop_name,
            "claim_description": self.claim_description,
            "document_hash": self.document_hash,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class NewClaim(Base):
    """
    Stores newly submitted insurance claims pending or completed investigation.
    """
    __tablename__ = "new_claims"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(64), unique=True, index=True, nullable=False)
    policy_number = Column(String(64), index=True, nullable=False)
    registration_number = Column(String(32), index=True, nullable=False)
    owner_name = Column(String(128), nullable=False)
    vehicle_make = Column(String(64), nullable=False)
    vehicle_model = Column(String(64), nullable=False)
    vehicle_class = Column(String(64), nullable=True)
    fuel_type = Column(String(32), nullable=True)
    policy_start_date = Column(Date, nullable=False)
    policy_expiry_date = Column(Date, nullable=False)
    accident_date = Column(Date, index=True, nullable=False)
    claim_amount = Column(Float, nullable=False)
    claim_category = Column(String(64), nullable=False)
    repair_shop_name = Column(String(128), nullable=True)
    claim_description = Column(Text, nullable=True)
    rc_document_hash = Column(String(64), index=True, nullable=True)
    raw_ml_features = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    duplicates = relationship("DuplicateClaimResult", back_populates="claim", cascade="all, delete-orphan")
    verification_report = relationship("VerificationReport", back_populates="claim", uselist=False, cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_new_reg_date", "registration_number", "accident_date"),
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "claim_id": self.claim_id,
            "policy_number": self.policy_number,
            "registration_number": self.registration_number,
            "owner_name": self.owner_name,
            "vehicle_make": self.vehicle_make,
            "vehicle_model": self.vehicle_model,
            "vehicle_class": self.vehicle_class,
            "fuel_type": self.fuel_type,
            "policy_start_date": self.policy_start_date.isoformat() if self.policy_start_date else None,
            "policy_expiry_date": self.policy_expiry_date.isoformat() if self.policy_expiry_date else None,
            "accident_date": self.accident_date.isoformat() if self.accident_date else None,
            "claim_amount": self.claim_amount,
            "claim_category": self.claim_category,
            "repair_shop_name": self.repair_shop_name,
            "claim_description": self.claim_description,
            "rc_document_hash": self.rc_document_hash,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class DuplicateClaimResult(Base):
    """
    Stores matches found during duplicate detection against historical and prior claims.
    """
    __tablename__ = "duplicate_claim_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(64), ForeignKey("new_claims.claim_id", ondelete="CASCADE"), index=True, nullable=False)
    matched_claim_id = Column(String(64), index=True, nullable=False)
    is_historical = Column(Boolean, default=True, nullable=False)
    match_category = Column(String(32), nullable=False)  # EXACT_DUPLICATE, POTENTIAL_DUPLICATE, REPEATED_CLAIM, NO_MATCH_FOUND
    similarity_score = Column(Float, nullable=False)     # 0.0 to 1.0
    matching_fields = Column(JSON, nullable=False)       # List of matched fields e.g. ["registration_number", "accident_date"]
    match_reason = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    claim = relationship("NewClaim", back_populates="duplicates")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "claim_id": self.claim_id,
            "matched_claim_id": self.matched_claim_id,
            "is_historical": self.is_historical,
            "match_category": self.match_category,
            "similarity_score": self.similarity_score,
            "matching_fields": self.matching_fields,
            "match_reason": self.match_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class VerificationReport(Base):
    """
    Consolidated investigation dossier capturing:
    - OCR extraction & confidence
    - RC deterministic verification
    - Policy coverage validation
    - ML predictions & meta-learner output
    - Multi-agent reasoning & senior review
    - Explainable demonstration risk score
    """
    __tablename__ = "verification_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(64), ForeignKey("new_claims.claim_id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    
    # OCR & RC Verification
    ocr_extracted_data = Column(JSON, nullable=True)
    ocr_confidence_scores = Column(JSON, nullable=True)
    ocr_missing_fields = Column(JSON, nullable=True)
    rc_verification_status = Column(String(32), nullable=True)  # MATCHED, PARTIALLY_MATCHED, MISMATCH_FOUND, INSUFFICIENT_DATA, MANUAL_REVIEW_REQUIRED
    rc_verification_details = Column(JSON, nullable=True)

    # Policy Validation
    policy_validation_status = Column(String(32), nullable=True)  # POLICY_ACTIVE, POLICY_NOT_STARTED, POLICY_EXPIRED, INSUFFICIENT_DATA
    policy_validation_details = Column(JSON, nullable=True)

    # ML Model Findings
    ml_prediction_results = Column(JSON, nullable=True)

    # Multi-Agent Outputs
    fraud_reasoning_summary = Column(JSON, nullable=True)
    senior_review_summary = Column(JSON, nullable=True)

    # Risk Scoring (Python Deterministic)
    demonstration_risk_score = Column(Float, nullable=True)  # 0 to 100
    risk_category = Column(String(16), nullable=True)         # LOW, MEDIUM, HIGH
    score_breakdown = Column(JSON, nullable=True)
    final_recommendation = Column(String(64), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    claim = relationship("NewClaim", back_populates="verification_report")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "claim_id": self.claim_id,
            "ocr_extracted_data": self.ocr_extracted_data,
            "ocr_confidence_scores": self.ocr_confidence_scores,
            "rc_verification_status": self.rc_verification_status,
            "rc_verification_details": self.rc_verification_details,
            "policy_validation_status": self.policy_validation_status,
            "policy_validation_details": self.policy_validation_details,
            "ml_prediction_results": self.ml_prediction_results,
            "fraud_reasoning_summary": self.fraud_reasoning_summary,
            "senior_review_summary": self.senior_review_summary,
            "demonstration_risk_score": self.demonstration_risk_score,
            "risk_category": self.risk_category,
            "score_breakdown": self.score_breakdown,
            "final_recommendation": self.final_recommendation,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

