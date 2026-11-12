from fastapi import APIRouter, UploadFile, File, HTTPException
from backend.services.ocr_service import process_rc_document
from backend.models.schemas import RCExtractionResult

router = APIRouter(prefix="/api/ocr", tags=["OCR & Document Extraction"])

@router.post("/extract-rc")
async def extract_rc_endpoint(file: UploadFile = File(...)):
    """
    Accepts an uploaded vehicle Registration Certificate (RC) document (PDF, PNG, JPG/JPEG).
    Validates magic bytes, computes SHA-256 hash, extracts all 12 target fields,
    masks chassis & engine numbers, and returns structured extraction metadata.
    """
    try:
        contents = await file.read()
        if not contents:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")
            
        result = process_rc_document(contents, file.filename or "unknown_rc_document")
        result.chassis_number = result.chassis_number_masked
        result.engine_number = result.engine_number_masked
        result.sha256_hash = result.document_hash
        
        extracted_copy = result.model_dump()
        extracted_copy["chassis_number"] = result.chassis_number_masked
        extracted_copy["engine_number"] = result.engine_number_masked
        result.extracted_data = extracted_copy
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"OCR Extraction failure: {str(e)}")

