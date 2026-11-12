import os
import pymupdf
from PIL import Image, ImageDraw, ImageFont

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures")
os.makedirs(FIXTURES_DIR, exist_ok=True)

def create_synthetic_pdf(filename: str, fields: dict):
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=420)  # Landscape card size
    
    # Title & Header
    rect = pymupdf.Rect(40, 30, 555, 60)
    page.draw_rect(rect, color=(0.1, 0.2, 0.4), fill=(0.95, 0.97, 1.0))
    page.insert_text(pymupdf.Point(70, 50), "DEMONSTRATION VEHICLE REGISTRATION CERTIFICATE", fontsize=12, fontname="helv", color=(0.1, 0.2, 0.5))
    page.insert_text(pymupdf.Point(140, 75), "(Academic Demonstration Document - Fictional Data)", fontsize=9, fontname="helv", color=(0.5, 0.5, 0.5))
    
    y = 110
    for label, val in fields.items():
        page.insert_text(pymupdf.Point(50, y), f"{label}:", fontsize=10, fontname="helv", color=(0.2, 0.2, 0.2))
        page.insert_text(pymupdf.Point(220, y), str(val), fontsize=10, fontname="helv", color=(0.0, 0.0, 0.0))
        y += 24
        
    out_path = os.path.join(FIXTURES_DIR, filename)
    doc.save(out_path)
    doc.close()
    print(f"Generated fixture PDF: {out_path}")
    return out_path

def create_synthetic_image(filename: str, fields: dict):
    img = Image.new("RGB", (600, 420), color=(250, 250, 252))
    draw = ImageDraw.Draw(img)
    
    # Header
    draw.rectangle([(30, 20), (570, 55)], fill=(225, 235, 250), outline=(50, 80, 150))
    draw.text((60, 30), "DEMONSTRATION VEHICLE REGISTRATION CERTIFICATE", fill=(20, 40, 100))
    
    y = 80
    for label, val in fields.items():
        draw.text((40, y), f"{label}: {val}", fill=(30, 30, 30))
        y += 26
        
    out_path = os.path.join(FIXTURES_DIR, filename)
    img.save(out_path)
    print(f"Generated fixture Image: {out_path}")
    return out_path

def generate_all_fixtures():
    # 1. Valid Standard RC
    valid_fields = {
        "Regn No": "DL04AB1001",
        "Owner Name": "Rajesh Kumar",
        "Maker": "Honda",
        "Model": "City",
        "Vehicle Class": "Motor Car (LMV)",
        "Fuel Type": "Petrol",
        "Date of Reg": "15/04/2021",
        "Valid Upto": "14/04/2036",
        "Colour": "Pearl White",
        "Chassis No": "MA3EYD21S00123456",
        "Engine No": "K12M1234567",
        "Hypothecation": "HDFC Bank Ltd"
    }
    create_synthetic_pdf("sample_rc_valid.pdf", valid_fields)
    create_synthetic_image("sample_rc_valid.png", valid_fields)

    # 2. Mismatch RC (Different registration and owner)
    mismatch_fields = {
        "Regn No": "MH01XY9999",
        "Owner Name": "Kunal Deshmukh",
        "Maker": "Hyundai",
        "Model": "Verna",
        "Vehicle Class": "Motor Car (LMV)",
        "Fuel Type": "Diesel",
        "Date of Reg": "10/08/2020",
        "Valid Upto": "09/08/2035",
        "Colour": "Phantom Black",
        "Chassis No": "MALC281CM00987654",
        "Engine No": "D4FB9876543",
        "Hypothecation": "None"
    }
    create_synthetic_pdf("sample_rc_mismatch.pdf", mismatch_fields)

    # 3. Missing Fields RC
    missing_fields = {
        "Regn No": "DL01AB5555",
        "Owner Name": "Anita Sharma",
        "Date of Reg": "01/01/2019"
    }
    create_synthetic_pdf("sample_rc_missing.pdf", missing_fields)

if __name__ == "__main__":
    generate_all_fixtures()

