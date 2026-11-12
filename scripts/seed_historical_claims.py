import os
import sys
import random
import hashlib
from datetime import date, timedelta
from typing import List, Dict, Any

# Ensure project root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy.dialects.postgresql import insert
from backend.database import SessionLocal, engine
from backend.models.db_models import HistoricalClaim

# Synthetic fictional lists for realistic demonstration
FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Reyansh", "Muhammad", "Sai",
    "Ayaan", "Krishna", "Ishaan", "Shaurya", "Rohan", "Rudra", "Kabir", "Pooja",
    "Ananya", "Diya", "Isha", "Aditi", "Pari", "Riya", "Kavya", "Sneha", "Neha",
    "Tanvi", "Meera", "Vikram", "Rahul", "Suresh", "Priya", "Sunita", "Deepak"
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Iyer", "Rao", "Malhotra", "Mehta", "Singh",
    "Bhatia", "Deshmukh", "Choudhury", "Nair", "Reddy", "Gupta", "Agarwal",
    "Chatterjee", "Banerjee", "Kulkarni", "Joshi", "Mishra", "Saxena", "Kapoor"
]

CITIES_STATE_CODES = [
    ("DL", "Delhi"), ("MH", "Mumbai"), ("KA", "Bengaluru"), ("TN", "Chennai"),
    ("HR", "Gurugram"), ("UP", "Noida"), ("TS", "Hyderabad"), ("GJ", "Ahmedabad")
]

CLAIM_CATEGORIES = [
    "Own Damage", "Third Party Collision", "Bumper & Dent", "Total Loss",
    "Glass & Windshield", "Hit and Run", "Theft", "Animal Impact", "Water Ingress"
]

REPAIR_SHOPS = [
    "Apex Auto Care Workshop", "Prime Star Collision Repair", "Metro City Garage",
    "Reliable Body Works", "Supreme Car Care & Restoration", "Zenith Motor Service",
    "Precision Auto Clinic", "National Garage & Spray Painters"
]

VEHICLE_MAKES_MODELS = [
    ("Maruti Suzuki", ["Swift", "Baleno", "Dzire", "Brezza", "Ertiga"]),
    ("Hyundai", ["i20", "Creta", "Verna", "Venue", "Grand i10"]),
    ("Tata Motors", ["Nexon", "Harrier", "Altroz", "Tiago", "Safari"]),
    ("Mahindra", ["XUV700", "Scorpio-N", "Thar", "Bolero"]),
    ("Honda", ["City", "Amaze", "Elevate"]),
    ("Toyota", ["Innova Crysta", "Fortuner", "Urban Cruiser", "Glanza"]),
    ("Kia", ["Seltos", "Sonet", "Carens"])
]

def generate_reg_number(state_code: str, num: int) -> str:
    series = chr(65 + (num // 1000) % 26) + chr(65 + (num // 100) % 26)
    rto = f"{(num % 20) + 1:02d}"
    digits = f"{(num * 37) % 9000 + 1000:04d}"
    return f"{state_code}{rto}{series}{digits}"

def generate_synthetic_claims(count: int = 250) -> List[Dict[str, Any]]:
    random.seed(42)  # Deterministic seed for reproducible testing
    claims = []
    
    start_date = date(2022, 1, 1)
    end_date = date(2025, 6, 30)
    day_span = (end_date - start_date).days

    for i in range(1, count + 1):
        claim_id = f"HIST-CLM-{10000 + i}"
        policy_num = f"POL-{2021 + (i % 4)}-{40000 + i * 3}"
        state_code, city = random.choice(CITIES_STATE_CODES)
        reg_no = generate_reg_number(state_code, i)
        owner_name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        accident_dt = start_date + timedelta(days=random.randint(0, day_span))
        claim_amt = round(random.uniform(8500, 385000), 2)
        category = random.choice(CLAIM_CATEGORIES)
        shop = random.choice(REPAIR_SHOPS)
        
        make, models = random.choice(VEHICLE_MAKES_MODELS)
        model = random.choice(models)
        
        desc = (
            f"Fictional claim report: Vehicle {make} {model} involved in {category.lower()} "
            f"incident near {city}. Vehicle inspected and repaired at {shop}."
        )
        doc_hash = hashlib.sha256(f"HIST_DOC_{claim_id}_{reg_no}".encode()).hexdigest()

        claims.append({
            "claim_id": claim_id,
            "policy_number": policy_num,
            "registration_number": reg_no,
            "owner_name": owner_name,
            "accident_date": accident_dt,
            "claim_amount": claim_amt,
            "claim_category": category,
            "repair_shop_name": shop,
            "claim_description": desc,
            "document_hash": doc_hash,
            "raw_ml_features": {
                "Make": make,
                "Model": model,
                "Year": accident_dt.year - random.randint(1, 6),
                "City": city
            }
        })

    # Specific Anchor Claims for College Viva Demonstrations
    # 1. Exact Duplicate Target
    claims.append({
        "claim_id": "HIST-DEMO-EXACT-001",
        "policy_number": "POL-992144",
        "registration_number": "DL04AB1001",
        "owner_name": "Rajesh Kumar",
        "accident_date": date(2024, 3, 15),
        "claim_amount": 45000.00,
        "claim_category": "Bumper & Dent",
        "repair_shop_name": "Apex Auto Care Workshop",
        "claim_description": "Front bumper crack and left headlight assembly damage during parking collision.",
        "document_hash": "a1b2c3d4e5f600112233445566778899aabbccddeeff00112233445566778899",
        "raw_ml_features": {"Make": "Honda", "Model": "City", "Year": 2021}
    })

    # 2. Repeated Claim Target (Same vehicle, earlier accident date)
    claims.append({
        "claim_id": "HIST-DEMO-REPEAT-002",
        "policy_number": "POL-883210",
        "registration_number": "MH12CD2002",
        "owner_name": "Sunita Rao",
        "accident_date": date(2023, 11, 10),
        "claim_amount": 78000.00,
        "claim_category": "Third Party Collision",
        "repair_shop_name": "Supreme Car Care & Restoration",
        "claim_description": "Rear left door and quarter panel damaged by commercial delivery vehicle.",
        "document_hash": hashlib.sha256("HIST_DOC_MH12CD2002_2023".encode()).hexdigest(),
        "raw_ml_features": {"Make": "Hyundai", "Model": "Creta", "Year": 2022}
    })

    # 3. High Risk / Suspicious Shop Target
    claims.append({
        "claim_id": "HIST-DEMO-SHOP-003",
        "policy_number": "POL-771199",
        "registration_number": "KA05EF3003",
        "owner_name": "Amit Singhania",
        "accident_date": date(2024, 8, 22),
        "claim_amount": 165000.00,
        "claim_category": "Total Loss",
        "repair_shop_name": "Prime Star Collision Repair",
        "claim_description": "Frontal collision during heavy rain on highway. Substantial chassis and radiator damage.",
        "document_hash": hashlib.sha256("HIST_DOC_KA05EF3003_2024".encode()).hexdigest(),
        "raw_ml_features": {"Make": "Toyota", "Model": "Innova Crysta", "Year": 2020}
    })

    return claims

def seed_database():
    """Insert synthetic historical claims into PostgreSQL idempotently."""
    session = SessionLocal()
    try:
        claims_data = generate_synthetic_claims(count=250)
        
        # Check existing count
        existing_count = session.query(HistoricalClaim).count()
        if existing_count >= len(claims_data):
            print(f"[SEED INFO] Database already contains {existing_count} historical claims. Idempotent check: no changes needed.")
            return

        stmt = insert(HistoricalClaim).values(claims_data)
        # On conflict do nothing on unique claim_id
        stmt = stmt.on_conflict_do_nothing(index_elements=["claim_id"])
        session.execute(stmt)
        session.commit()
        
        final_count = session.query(HistoricalClaim).count()
        print(f"[SEED SUCCESS] Seeded {final_count} historical claims into table 'historical_claims'.")
    except Exception as e:
        session.rollback()
        print(f"[SEED ERROR] Seeding failed: {str(e)}")
        raise
    finally:
        session.close()

if __name__ == "__main__":
    seed_database()

