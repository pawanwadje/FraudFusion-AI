"""
FraudFusion AI — Demonstration Database Reset Utility
------------------------------------------------------
Clears newly submitted test claims, duplicate results, and verification dossiers
from Neon PostgreSQL while preserving all 253 seeded historical demonstration records.

Usage:
  python scripts/reset_demo_database.py
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from backend.database import SessionLocal
from backend.models.db_models import NewClaim, DuplicateClaimResult, VerificationReport, HistoricalClaim

def reset_demonstration_database():
    db = SessionLocal()
    try:
        print("=" * 70)
        print(" FRAUDFUSION AI — DEMONSTRATION DATABASE RESET")
        print("=" * 70)
        
        hist_count = db.query(HistoricalClaim).count()
        new_count = db.query(NewClaim).count()
        dup_count = db.query(DuplicateClaimResult).count()
        rep_count = db.query(VerificationReport).count()
        
        print(f"Current State before reset:")
        print(f"  • Seeded Historical Claims: {hist_count}")
        print(f"  • New Test Claims:          {new_count}")
        print(f"  • Duplicate Match Records:  {dup_count}")
        print(f"  • Verification Dossiers:    {rep_count}")
        
        print("\nPurging test claims and generated results...")
        d1 = db.query(DuplicateClaimResult).delete()
        d2 = db.query(VerificationReport).delete()
        d3 = db.query(NewClaim).delete()
        db.commit()
        
        print(f"Successfully cleared:")
        print(f"  ✓ {d3} submitted test claims deleted")
        print(f"  ✓ {d1} duplicate match results deleted")
        print(f"  ✓ {d2} verification reports deleted")
        print(f"\nRemaining Seeded Historical Baseline: {hist_count} records (Intact & Healthy)")
        print("=" * 70)
        print("Database is now in pristine state, ready for faculty demonstration!")
        print("=" * 70)
        
    except Exception as e:
        db.rollback()
        print(f"[!] Error resetting database: {str(e)}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    reset_demonstration_database()
