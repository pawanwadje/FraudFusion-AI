import os
import pytest
from fastapi.testclient import TestClient
from app import app
from backend.services.ocr_service import (
    validate_magic_bytes, mask_sensitive_identifier,
    normalize_indian_reg_number, parse_date_to_iso,
    process_rc_document
)

client = TestClient(app)

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures")

def test_magic_bytes_validation():
    """Verify content-based magic bytes detection."""
    # PDF
    assert validate_magic_bytes(b"%PDF-1.4 test content") == "pdf"
    # PNG
    assert validate_magic_bytes(b"\x89PNG\r\n\x1a\nfakeimage") == "png"
    # JPEG
    assert validate_magic_bytes(b"\xff\xd8\xff\xe0fakejpeg") == "jpeg"
    # Unsupported executable / text
    with pytest.raises(ValueError, match="Unsupported or invalid file format"):
        validate_magic_bytes(b"Plain text not an image or pdf")
    with pytest.raises(ValueError, match="Unsupported or invalid file format"):
        validate_magic_bytes(b"MZ\x90\x00executable")

def test_file_size_limit():
    """Verify files exceeding 5MB are rejected."""
    huge_bytes = b"%PDF-" + b"0" * (6 * 1024 * 1024)
    with pytest.raises(ValueError, match="File size exceeds maximum allowed limit"):
        validate_magic_bytes(huge_bytes)

def test_masking_sensitive_identifiers():
    """Verify chassis and engine numbers are properly masked."""
    chassis = "MA3EYD21S00123456"
    engine = "K12M1234567"
    masked_chassis = mask_sensitive_identifier(chassis)
    masked_engine = mask_sensitive_identifier(engine)
    
    assert masked_chassis.endswith("3456")
    assert "MA3EYD21S001" not in masked_chassis
    assert masked_chassis.startswith("XXXXXXXXXXXX")

    assert masked_engine.endswith("4567")
    assert "K12M123" not in masked_engine
    assert masked_engine.startswith("XXXXXXX")

    # None and empty handling
    assert mask_sensitive_identifier(None) is None
    assert mask_sensitive_identifier("") is None

def test_indian_reg_number_normalization():
    """Verify Indian vehicle registration normalization and OCR error tolerance."""
    assert normalize_indian_reg_number("DL 04 AB 1001") == "DL04AB1001"
    assert normalize_indian_reg_number("mh-12-cd-2002") == "MH12CD2002"
    # OCR confusion: letter O instead of 0 in digit section
    assert normalize_indian_reg_number("DL04AB1OO1") == "DL04AB1001"
    # OCR confusion: letter I instead of 1 in digit section
    assert normalize_indian_reg_number("DL04ABI00I") == "DL04AB1001"

def test_date_parser_to_iso():
    """Verify handling of DD/MM/YYYY, DD-MM-YYYY, and DD MMM YYYY."""
    assert parse_date_to_iso("15/04/2021") == "2021-04-15"
    assert parse_date_to_iso("15-04-2021") == "2021-04-15"
    assert parse_date_to_iso("15 Apr 2021") == "2021-04-15"
    assert parse_date_to_iso("2021-04-15") == "2021-04-15"
    assert parse_date_to_iso("invalid-date") is None

def test_valid_pdf_rc_extraction():
    """Verify extraction of all target fields from synthetic valid PDF fixture."""
    valid_pdf_path = os.path.join(FIXTURES_DIR, "sample_rc_valid.pdf")
    assert os.path.exists(valid_pdf_path), f"Fixture not found at {valid_pdf_path}"
    
    with open(valid_pdf_path, "rb") as f:
        pdf_bytes = f.read()

    result = process_rc_document(pdf_bytes, "sample_rc_valid.pdf")
    
    assert result.registration_number == "DL04AB1001"
    assert result.owner_name == "Rajesh Kumar"
    assert result.vehicle_make == "Honda"
    assert result.vehicle_model == "City"
    assert result.vehicle_class == "Motor Car (LMV)"
    assert result.fuel_type == "PETROL"
    assert result.registration_date == "2021-04-15"
    assert result.validity_date == "2036-04-14"
    assert result.vehicle_color == "Pearl White"
    assert result.chassis_number_masked.endswith("3456")
    assert result.engine_number_masked.endswith("4567")
    assert result.hypothecation == "HDFC Bank Ltd"
    assert result.overall_confidence > 0.80
    assert result.is_manual_review_needed is False
    assert len(result.document_hash) == 64

def test_missing_fields_pdf_extraction():
    """Verify handling when RC document is missing fields."""
    missing_pdf_path = os.path.join(FIXTURES_DIR, "sample_rc_missing.pdf")
    with open(missing_pdf_path, "rb") as f:
        pdf_bytes = f.read()

    result = process_rc_document(pdf_bytes, "sample_rc_missing.pdf")
    
    assert result.registration_number == "DL01AB5555"
    assert result.owner_name == "Anita Sharma"
    assert "vehicle_make" in result.missing_fields
    assert "vehicle_model" in result.missing_fields
    assert "chassis_number" in result.missing_fields

def test_ocr_api_endpoint_upload():
    """Verify FastAPI /api/ocr/extract-rc endpoint with multipart file upload."""
    valid_pdf_path = os.path.join(FIXTURES_DIR, "sample_rc_valid.pdf")
    with open(valid_pdf_path, "rb") as f:
        response = client.post(
            "/api/ocr/extract-rc",
            files={"file": ("sample_rc_valid.pdf", f, "application/pdf")}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["registration_number"] == "DL04AB1001"
    assert data["owner_name"] == "Rajesh Kumar"
    assert data["chassis_number_masked"].endswith("3456")

def test_ocr_api_endpoint_unsupported_file():
    """Verify FastAPI /api/ocr/extract-rc rejects unsupported files with 400 Bad Request."""
    response = client.post(
        "/api/ocr/extract-rc",
        files={"file": ("fake.txt", b"plain text not a pdf or image", "text/plain")}
    )
    assert response.status_code == 400
    assert "Unsupported or invalid file format" in response.json()["detail"]

def test_valid_png_image_extraction():
    """Verify image OCR extraction on sample_rc_valid.png."""
    png_path = os.path.join(FIXTURES_DIR, "sample_rc_valid.png")
    with open(png_path, "rb") as f:
        png_bytes = f.read()

    result = process_rc_document(png_bytes, "sample_rc_valid.png")
    assert result.registration_number == "DL04AB1001"
    assert result.owner_name == "Rajesh Kumar"
    assert result.vehicle_make.lower() == "honda"
    assert result.vehicle_model.lower() == "city"
    assert result.chassis_number_masked.endswith("3456")
    assert result.engine_number_masked.endswith("4567")

def test_ocr_api_endpoint_png_upload():
    """Verify FastAPI /api/ocr/extract-rc endpoint with PNG image upload."""
    png_path = os.path.join(FIXTURES_DIR, "sample_rc_valid.png")
    with open(png_path, "rb") as f:
        response = client.post(
            "/api/ocr/extract-rc",
            files={"file": ("sample_rc_valid.png", f, "image/png")}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["registration_number"] == "DL04AB1001"
    assert data["owner_name"] == "Rajesh Kumar"
    assert "extracted_data" in data
    assert data["extracted_data"]["registration_number"] == "DL04AB1001"

