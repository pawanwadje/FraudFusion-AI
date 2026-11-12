import pytest
from datetime import date
from sqlalchemy import text
from backend.database import SessionLocal, engine, verify_connection_with_retry
from backend.models.db_models import HistoricalClaim, NewClaim, DuplicateClaimResult, VerificationReport
from scripts.seed_historical_claims import seed_database

def test_database_connection():
    """Verify successful connection to Neon PostgreSQL."""
    assert verify_connection_with_retry(engine, max_retries=2) is True

def test_tables_exist():
    """Verify all 4 core tables exist in the database."""
    with engine.connect() as conn:
        tables = conn.execute(text(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        )).scalars().all()
        
    required_tables = {"historical_claims", "new_claims", "duplicate_claim_results", "verification_reports"}
    for t in required_tables:
        assert t in tables, f"Missing required table: {t}"

def test_historical_claims_seeding_and_idempotency():
    """Verify historical claim seeding count and idempotency."""
    session = SessionLocal()
    try:
        initial_count = session.query(HistoricalClaim).count()
        assert initial_count >= 250, f"Expected at least 250 seeded claims, found {initial_count}"

        # Test specific demo anchor claims
        exact_demo = session.query(HistoricalClaim).filter_by(claim_id="HIST-DEMO-EXACT-001").first()
        assert exact_demo is not None
        assert exact_demo.registration_number == "DL04AB1001"
        assert exact_demo.claim_amount == 45000.00

        repeat_demo = session.query(HistoricalClaim).filter_by(claim_id="HIST-DEMO-REPEAT-002").first()
        assert repeat_demo is not None
        assert repeat_demo.registration_number == "MH12CD2002"

        # Run seed again to ensure idempotency does not add duplicate rows
        seed_database()
        post_count = session.query(HistoricalClaim).count()
        assert post_count == initial_count
    finally:
        session.close()

def test_new_claim_insertion_and_duplicate_prevention():
    """Verify insertion of new claims and prevention of duplicate claim_id."""
    session = SessionLocal()
    test_claim_id = "TEST-CLAIM-9999"
    try:
        # Clean up any prior test run
        session.query(NewClaim).filter_by(claim_id=test_claim_id).delete()
        session.commit()

        claim = NewClaim(
            claim_id=test_claim_id,
            policy_number="POL-TEST-001",
            registration_number="DL01AB9999",
            owner_name="Test User",
            vehicle_make="Honda",
            vehicle_model="City",
            vehicle_class="Sedan",
            fuel_type="Petrol",
            policy_start_date=date(2024, 1, 1),
            policy_expiry_date=date(2025, 1, 1),
            accident_date=date(2024, 6, 15),
            claim_amount=25000.0,
            claim_category="Own Damage",
            repair_shop_name="Test Garage",
            claim_description="Test claim description for DB integration"
        )
        session.add(claim)
        session.commit()

        # Query back
        saved = session.query(NewClaim).filter_by(claim_id=test_claim_id).first()
        assert saved is not None
        assert saved.owner_name == "Test User"
        assert saved.claim_amount == 25000.0

        # Attempt to insert identical claim_id (should violate unique constraint)
        duplicate_claim = NewClaim(
            claim_id=test_claim_id,
            policy_number="POL-TEST-DIFF",
            registration_number="DL01AB9999",
            owner_name="Another User",
            vehicle_make="Honda",
            vehicle_model="City",
            policy_start_date=date(2024, 1, 1),
            policy_expiry_date=date(2025, 1, 1),
            accident_date=date(2024, 6, 15),
            claim_amount=30000.0,
            claim_category="Own Damage"
        )
        session.add(duplicate_claim)
        with pytest.raises(Exception):
            session.commit()
        session.rollback()

    finally:
        # Cleanup
        session.query(NewClaim).filter_by(claim_id=test_claim_id).delete()
        session.commit()
        session.close()
