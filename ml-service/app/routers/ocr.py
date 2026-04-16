"""
KrishiSahayak - OCR Router
Extracts soil data from uploaded soil report images.
- With GEMINI_API_KEY: uses Gemini Vision for accurate OCR
- Without API key: returns a message to enter values manually
"""

import io
import json
import logging
import os
import re
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()
logger = logging.getLogger(__name__)

# Conditionally import Gemini
GEMINI_AVAILABLE = False
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    logger.info("google-genai not installed. OCR will use basic mode.")

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

GEMINI_MODEL = "gemini-2.5-flash"

OCR_PROMPT = """This is a soil health card or soil lab report from India.
Extract the following values and return ONLY a JSON object:
{
  "N": <nitrogen value in kg/ha or null>,
  "P": <phosphorus value in kg/ha or null>,
  "K": <potassium value in kg/ha or null>,
  "pH": <pH value as decimal or null>,
  "organic_carbon": <OC percentage or null>,
  "confidence": <0.0 to 1.0 confidence score>,
  "raw_text": "<relevant text found>",
  "extraction_notes": "<any important notes>"
}

If values are in different units (ppm, mg/kg), convert to kg/ha where possible.
Return ONLY the JSON, no other text."""


class ExtractedSoilData(BaseModel):
    N: Optional[float] = None
    P: Optional[float] = None
    K: Optional[float] = None
    pH: Optional[float] = None
    organic_carbon: Optional[float] = None
    confidence: float = 0.0
    raw_text: str = ""
    extraction_notes: str = ""


def _is_gemini_configured() -> bool:
    return GEMINI_AVAILABLE and bool(os.getenv("GEMINI_API_KEY"))


@router.post("/ocr/extract-soil", response_model=ExtractedSoilData)
async def extract_soil_data(file: UploadFile = File(...)):
    """
    Upload a soil health card / lab report image.
    If Gemini API key is configured, uses AI vision for extraction.
    Otherwise, returns a prompt to enter values manually.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are accepted.")

    image_data = await file.read()
    if len(image_data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large. Max 10MB.")

    # ── Mode 1: Gemini Vision OCR ────────────────────────────────
    if _is_gemini_configured() and PIL_AVAILABLE:
        try:
            pil_image = Image.open(io.BytesIO(image_data))
            buf = io.BytesIO()
            pil_image.save(buf, format="PNG")
            png_bytes = buf.getvalue()

            api_key = os.getenv("GEMINI_API_KEY")
            client = genai.Client(api_key=api_key)
            contents = [
                types.Part.from_bytes(data=png_bytes, mime_type="image/png"),
                types.Part(text=OCR_PROMPT),
            ]

            response = await client.aio.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
            )
            response_text = response.text.strip()

            # Strip markdown fences if present
            if "```" in response_text:
                lines = response_text.split("\n")
                response_text = "\n".join(l for l in lines if not l.startswith("```"))

            extracted = json.loads(response_text)
            return ExtractedSoilData(**extracted)

        except json.JSONDecodeError:
            logger.error("Failed to parse OCR response as JSON")
            return ExtractedSoilData(
                confidence=0.0,
                raw_text="Could not parse soil data from image",
                extraction_notes="AI could not read the image clearly. Please enter values manually.",
            )
        except Exception as e:
            logger.error(f"Gemini OCR error: {e}")
            # Fall through to offline mode
            pass

    # ── Mode 2: Offline (no API key) ─────────────────────────────
    # Accept the image but tell the user to enter values manually
    logger.info("OCR running in offline mode (no GEMINI_API_KEY)")
    return ExtractedSoilData(
        confidence=0.1,
        raw_text="Image received successfully",
        extraction_notes="AI OCR is not configured. Please enter your soil values (N, P, K, pH) manually from your Soil Health Card.",
    )


@router.get("/ocr/status")
async def ocr_status():
    """Check OCR availability."""
    return {
        "gemini_configured": _is_gemini_configured(),
        "mode": "gemini" if _is_gemini_configured() else "offline",
        "message": "AI Vision OCR active" if _is_gemini_configured() else "Offline mode - manual entry only",
    }
