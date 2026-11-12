import io
import re
import hashlib
import logging
from typing import Dict, Any, Tuple, Optional, List
from datetime import datetime
import pymupdf  # PyMuPDF
from PIL import Image

try:
    from rapidocr_onnxruntime import RapidOCR
    rapid_ocr_engine = RapidOCR()
except Exception:
    rapid_ocr_engine = None

try:
    import pytesseract
except ImportError:
    pytesseract = None

from backend.models.schemas import RCExtractionResult

logger = logging.getLogger("fraudfusion.ocr")

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
MAX_PDF_PAGES = 3

MAGIC_BYTES = {
    "pdf": b"%PDF-",
    "png": b"\x89PNG\r\n\x1a\n",
    "jpeg": b"\xff\xd8\xff"
}

INDIAN_STATE_CODES = [
    "AN", "AP", "AR", "AS", "BR", "CH", "CG", "DN", "DD", "DL", "GA", "GJ", "HR",
    "HP", "JK", "JH", "KA", "KL", "LA", "LD", "MP", "MH", "MN", "ML", "MZ", "NL",
    "OD", "PY", "PB", "RJ", "SK", "TN", "TS", "TR", "UP", "UK", "WB"
]

def validate_magic_bytes(file_bytes: bytes) -> str:
    """Validate file content using magic bytes. Returns detected format or raises ValueError."""
    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError(f"File size exceeds maximum allowed limit of {MAX_FILE_SIZE // (1024 * 1024)} MB.")
    
    if file_bytes.startswith(MAGIC_BYTES["pdf"]):
        return "pdf"
    elif file_bytes.startswith(MAGIC_BYTES["png"]):
        return "png"
    elif file_bytes.startswith(MAGIC_BYTES["jpeg"]) or (len(file_bytes) >= 2 and file_bytes[:2] == b"\xff\xd8"):
        return "jpeg"
    else:
        raise ValueError("Unsupported or invalid file format. Supported formats: PDF, PNG, JPG/JPEG.")

def mask_sensitive_identifier(val: Optional[str], keep_last: int = 4) -> Optional[str]:
    """Mask chassis or engine number, keeping only the last N characters."""
    if not val:
        return None
    val_clean = val.strip().replace(" ", "").replace("-", "")
    if len(val_clean) <= keep_last:
        return "*" * len(val_clean)
    masked_part = "X" * (len(val_clean) - keep_last)
    visible_part = val_clean[-keep_last:]
    return masked_part + visible_part

def normalize_indian_reg_number(raw_reg: str) -> str:
    """
    Normalizes Indian vehicle registration numbers:
    - Removes spaces, hyphens, dots.
    - Uppercases.
    - Resolves typical OCR character confusions (e.g. 'O'/'Q' -> '0' in digit zones, '0' -> 'O' in state zone).
    - Extracts standard Indian pattern (e.g. DL04AB1001).
    """
    if not raw_reg:
        return ""
    clean = re.sub(r'[^A-Za-z0-9]', '', raw_reg).upper()
    if len(clean) < 6:
        return clean
    
    # State code: first 2 characters should be alpha
    state = clean[:2].replace('0', 'O')
    
    # District / RTO code: next 2 characters should be digits
    rto = clean[2:4]
    rto = rto.replace('O', '0').replace('Q', '0').replace('I', '1').replace('L', '1')
    
    # Remainder
    remainder = clean[4:]
    if len(remainder) >= 4:
        series = remainder[:-4]
        digits = remainder[-4:].replace('O', '0').replace('Q', '0').replace('I', '1').replace('L', '1')
        candidate = f"{state}{rto}{series}{digits}"
    else:
        candidate = f"{state}{rto}{remainder}"
        
    # Strictly extract Indian registration pattern if present
    match = re.search(r'([A-Z]{2}[0-9]{1,2}[A-Z]{1,3}[0-9]{4})', candidate)
    if match:
        return match.group(1)
        
    return candidate

def parse_date_to_iso(date_str: str) -> Optional[str]:
    """Parse dates in formats like DD/MM/YYYY, DD-MM-YYYY, DD MMM YYYY, YYYY-MM-DD into ISO YYYY-MM-DD."""
    if not date_str:
        return None
    cleaned = date_str.strip().replace(".", "-").replace("/", "-")
    patterns = [
        ("%d-%m-%Y", 10),
        ("%d-%b-%Y", 11),
        ("%d-%B-%Y", 12),
        ("%Y-%m-%d", 10),
        ("%d %b %Y", 11),
        ("%d %B %Y", 12),
        ("%d %m %Y", 10),
    ]
    for fmt, _ in patterns:
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None

def extract_text_from_pdf(file_bytes: bytes) -> Tuple[str, int]:
    """Extract text layer from PDF using PyMuPDF."""
    doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    page_count = len(doc)
    if page_count > MAX_PDF_PAGES:
        doc.close()
        raise ValueError(f"PDF exceeds maximum page limit of {MAX_PDF_PAGES} pages (found {page_count}).")
    
    full_text = []
    for page in doc:
        full_text.append(page.get_text("text"))
    doc.close()
    return "\n".join(full_text), page_count

def extract_text_from_image(file_bytes: bytes) -> str:
    """Extract text from image using RapidOCR (PaddleOCR), with pytesseract fallback."""
    # 1. Primary: RapidOCR (PaddleOCR ONNX - self-contained, no external system binaries needed)
    if rapid_ocr_engine is not None:
        try:
            img = Image.open(io.BytesIO(file_bytes))
            if img.mode != "RGB":
                img = img.convert("RGB")
            import numpy as np
            img_np = np.array(img)
            result, _ = rapid_ocr_engine(img_np)
            if result:
                lines = [str(line_info[1]) for line_info in result if line_info and len(line_info) > 1]
                if lines:
                    return "\n".join(lines)
        except Exception as e:
            logger.warning(f"RapidOCR extraction failed: {str(e)}")

    # 2. Secondary fallback: pytesseract
    if pytesseract:
        try:
            img = Image.open(io.BytesIO(file_bytes))
            img_gray = img.convert("L")
            text = pytesseract.image_to_string(img_gray, timeout=5)
            if text and text.strip():
                return text
        except Exception as e:
            logger.warning(f"pytesseract extraction failed or timed out: {str(e)}")

    logger.warning("No OCR engine available or no text could be recognized from the image.")
    return ""

def parse_rc_fields(raw_text: str) -> Dict[str, Any]:
    """
    Deterministic rule-based field extractor targeting all 12 standard RC fields.
    Extracts values, confidence scores, and missing fields.
    """
    fields: Dict[str, Optional[str]] = {
        "registration_number": None,
        "owner_name": None,
        "vehicle_make": None,
        "vehicle_model": None,
        "vehicle_class": None,
        "fuel_type": None,
        "registration_date": None,
        "validity_date": None,
        "vehicle_color": None,
        "chassis_number": None,
        "engine_number": None,
        "hypothecation": None
    }
    confidences: Dict[str, float] = {}

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    # 1. Registration Number
    reg_match = re.search(
        r'(?:REGN\.?\s*NO|REGISTRATION\s*NO|REG\s*NO)[\s.:\-]+([A-Z0-9 \t\-]{6,15})',
        raw_text, re.IGNORECASE
    )
    if not reg_match:
        # Fallback to direct regex pattern matching Indian number plates
        reg_match = re.search(
            r'\b([A-Z]{2}[0-9OQLI]{1,2}[A-Z]{1,3}[0-9OQLI]{4})\b',
            raw_text, re.IGNORECASE
        )
    if reg_match:
        raw_reg = reg_match.group(1).strip()
        norm_reg = normalize_indian_reg_number(raw_reg)
        fields["registration_number"] = norm_reg
        confidences["registration_number"] = 0.95 if norm_reg[:2] in INDIAN_STATE_CODES else 0.75

    # 2. Owner Name
    owner_match = re.search(
        r'(?:OWNER\s*NAME|REGISTERED\s*OWNER|REG\.?\s*OWNER|NAME)[\s.:\-]+([A-Za-z \t.]{3,40})(?=\n|$|,)',
        raw_text, re.IGNORECASE
    )
    if owner_match:
        name = owner_match.group(1).strip()
        clean_name = re.sub(r'^(SHRI|SMT|MR|MRS|MS|DR|COL|CAPT)\.?\s+', '', name, flags=re.IGNORECASE).strip()
        if len(clean_name) > 2:
            fields["owner_name"] = clean_name
            confidences["owner_name"] = 0.90

    # 3. Vehicle Manufacturer (Make)
    make_match = re.search(
        r'(?:MAKER\s*NAME|MAKER|MANUFACTURER|MAKE)[\s.:\-]+([A-Za-z0-9 \t&]{2,30})(?=\n|$|,)',
        raw_text, re.IGNORECASE
    )
    if make_match:
        fields["vehicle_make"] = make_match.group(1).strip()
        confidences["vehicle_make"] = 0.85

    # 4. Vehicle Model
    model_match = re.search(
        r'(?:MAKER\s*MODEL|VEHICLE\s*MODEL|MODEL)[\s.:\-]+([A-Za-z0-9 \t\-_]{2,30})(?=\n|$|,)',
        raw_text, re.IGNORECASE
    )
    if model_match:
        fields["vehicle_model"] = model_match.group(1).strip()
        confidences["vehicle_model"] = 0.85

    # 5. Vehicle Class
    class_match = re.search(
        r'(?:VEHICLE\s*CLASS|VCH\s*CLASS|CLASS)[\s.:\-]+([A-Za-z0-9 \t\(\)\/\-]{3,35})(?=\n|$|,)',
        raw_text, re.IGNORECASE
    )
    if class_match:
        fields["vehicle_class"] = class_match.group(1).strip()
        confidences["vehicle_class"] = 0.85

    # 6. Fuel Type
    fuel_match = re.search(
        r'(?:FUEL\s*TYPE|FUEL)[\s.:\-]+(PETROL|DIESEL|CNG|ELECTRIC|HYBRID|LPG)(?=\n|$|\s|,)',
        raw_text, re.IGNORECASE
    )
    if fuel_match:
        fields["fuel_type"] = fuel_match.group(1).upper()
        confidences["fuel_type"] = 0.95

    # 7. Registration Date
    reg_date_match = re.search(
        r'(?:DATE\s*OF\s*REG|REGISTRATION\s*DATE|REG\s*DATE)[\s.:\-]+([0-9]{1,2}[\/\-.][A-Za-z0-9]{2,3}[\/\-.][0-9]{2,4})',
        raw_text, re.IGNORECASE
    )
    if reg_date_match:
        iso_date = parse_date_to_iso(reg_date_match.group(1))
        if iso_date:
            fields["registration_date"] = iso_date
            confidences["registration_date"] = 0.90

    # 8. Validity Date / Fitness Valid Upto
    valid_date_match = re.search(
        r'(?:FITNESS\s*UPTO|REG\s*VALIDITY|VALID\s*UPTO|EXPIRY\s*DATE)[\s.:\-]+([0-9]{1,2}[\/\-.][A-Za-z0-9]{2,3}[\/\-.][0-9]{2,4})',
        raw_text, re.IGNORECASE
    )
    if valid_date_match:
        iso_valid = parse_date_to_iso(valid_date_match.group(1))
        if iso_valid:
            fields["validity_date"] = iso_valid
            confidences["validity_date"] = 0.90

    # 9. Vehicle Colour
    colour_match = re.search(
        r'(?:COLOUR|COLOR)[\s.:\-]+([A-Za-z \t]{3,20})(?=\n|$|,)',
        raw_text, re.IGNORECASE
    )
    if colour_match:
        fields["vehicle_color"] = colour_match.group(1).strip()
        confidences["vehicle_color"] = 0.80

    # 10. Chassis Number
    chassis_match = re.search(
        r'(?:CHASSIS\s*NO|CHASSIS|VIN)[\s.:\-]+([A-Z0-9]{10,22})',
        raw_text, re.IGNORECASE
    )
    if chassis_match:
        fields["chassis_number"] = chassis_match.group(1).strip()
        confidences["chassis_number"] = 0.95

    # 11. Engine Number
    engine_match = re.search(
        r'(?:ENGINE\s*NO|MOTOR\s*NO|ENGINE)[\s.:\-]+([A-Z0-9]{6,20})',
        raw_text, re.IGNORECASE
    )
    if engine_match:
        fields["engine_number"] = engine_match.group(1).strip()
        confidences["engine_number"] = 0.90

    # 12. Hypothecation Details
    hyp_match = re.search(
        r'(?:HYPOTHECATED\s*TO|FINANCED\s*BY|HYPOTHECATION|HPA)[\s.:\-]+([A-Za-z0-9 \t.,&\-]{3,40})(?=\n|$)',
        raw_text, re.IGNORECASE
    )
    if hyp_match:
        fields["hypothecation"] = hyp_match.group(1).strip()
        confidences["hypothecation"] = 0.80

    # Compute missing fields
    missing_fields = [k for k, v in fields.items() if not v]
    
    # Calculate overall confidence
    if confidences:
        overall_confidence = float(round(sum(confidences.values()) / len(confidences), 2))
    else:
        overall_confidence = 0.0

    return {
        "fields": fields,
        "confidences": confidences,
        "missing_fields": missing_fields,
        "overall_confidence": overall_confidence
    }

def process_rc_document(file_bytes: bytes, file_name: str) -> RCExtractionResult:
    """
    Main processing pipeline for uploaded RC documents:
    1. Validates magic bytes (format security).
    2. Computes SHA-256 document hash.
    3. Extracts text via PyMuPDF (PDF) or OCR (Images).
    4. Deterministically extracts 12 target fields.
    5. Masks chassis and engine numbers.
    6. Identifies missing fields and returns structured result.
    """
    file_type = validate_magic_bytes(file_bytes)
    doc_hash = hashlib.sha256(file_bytes).hexdigest()
    
    page_count = 1
    raw_text = ""
    
    if file_type == "pdf":
        raw_text, page_count = extract_text_from_pdf(file_bytes)
        if not raw_text.strip():
            # If PDF text layer is blank, attempt image extraction on first page
            doc = pymupdf.open(stream=file_bytes, filetype="pdf")
            if len(doc) > 0:
                page = doc[0]
                pix = page.get_pixmap(dpi=150)
                img_bytes = pix.tobytes("png")
                raw_text = extract_text_from_image(img_bytes)
            doc.close()
    else:
        raw_text = extract_text_from_image(file_bytes)

    parsed = parse_rc_fields(raw_text)
    f = parsed["fields"]
    
    chassis_raw = f.get("chassis_number")
    engine_raw = f.get("engine_number")

    is_manual_review_needed = (
        parsed["overall_confidence"] < 0.60 or
        not f.get("registration_number") or
        not f.get("owner_name")
    )

    return RCExtractionResult(
        document_hash=doc_hash,
        file_name=file_name,
        file_type=file_type,
        page_count=page_count,
        overall_confidence=parsed["overall_confidence"],
        
        registration_number=f.get("registration_number"),
        owner_name=f.get("owner_name"),
        vehicle_make=f.get("vehicle_make"),
        vehicle_model=f.get("vehicle_model"),
        vehicle_class=f.get("vehicle_class"),
        fuel_type=f.get("fuel_type"),
        registration_date=f.get("registration_date"),
        validity_date=f.get("validity_date"),
        vehicle_color=f.get("vehicle_color"),
        
        chassis_number_masked=mask_sensitive_identifier(chassis_raw),
        engine_number_masked=mask_sensitive_identifier(engine_raw),
        chassis_number_raw=chassis_raw,
        engine_number_raw=engine_raw,
        
        hypothecation=f.get("hypothecation"),
        field_confidences=parsed["confidences"],
        missing_fields=parsed["missing_fields"],
        raw_text_preview=raw_text[:500] if raw_text else "No machine-readable text detected.",
        is_manual_review_needed=is_manual_review_needed
    )
