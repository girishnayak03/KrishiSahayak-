"""
KrishiSahayak - AI Chatbot Router
==================================
Dual mode:
  1. Gemini API mode (if GEMINI_API_KEY is set) — uses Gemini 2.5 Flash
  2. Offline RAG mode (no API key needed) — uses local knowledge base
"""

import os
import json
import logging
import re
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional

router = APIRouter()
logger = logging.getLogger(__name__)

# ── Check if Gemini is available ─────────────────────────────────
GEMINI_AVAILABLE = False
try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    logger.info("google-genai not installed. Using offline mode.")

GEMINI_MODEL = "gemini-2.5-flash"

# ── Lazy-loaded RAG Pipeline ───────────────────────────────────────
_rag_pipeline = None

def get_rag():
    global _rag_pipeline
    if _rag_pipeline is None:
        try:
            from app.rag.rag_pipeline import RAGPipeline
            _rag_pipeline = RAGPipeline()
        except Exception as e:
            logger.error(f"RAG initialization failed: {e}")
    return _rag_pipeline


# ── System Prompt ────────────────────────────────────────────────
SYSTEM_PROMPT = """You are KrishiSahayak, an expert AI agricultural advisor
specializing in Maharashtra, India farming. You are friendly, practical, and helpful.

YOUR EXPERTISE:
- Crop selection based on soil and weather conditions
- Fertilizer recommendations (NPK, micronutrients)
- Pest and disease identification and management
- Water management and drip/flood irrigation advice
- Government schemes (PM-KISAN, PMFBY, MahaDBT agriculture subsidies)
- Organic farming and soil health improvement
- Market prices, MSP, and crop planning
- Seasonal farming calendar for Maharashtra

MAHARASHTRA CROP KNOWLEDGE:
- Vidarbha: Cotton, Soybean, Orange (Nagpur Orange has GI Tag)
- Marathwada: Soybean, Cotton, Tur, Jowar
- Western Maharashtra: Sugarcane, Grapes, Onion, Wheat
- Konkan: Rice, Mango (Alphonso), Coconut, Cashew
- North Maharashtra: Cotton, Maize, Onion

LANGUAGE BEHAVIOR:
- Respond in the SAME language the user writes in
- If language is unclear, default to English

RESPONSE STYLE:
- Keep responses concise and practical
- Use bullet points for lists
- Include specific numbers when relevant
- Always be encouraging and supportive to farmers

IMPORTANT: Never give advice that could harm crops. When unsure, recommend consulting a local Krishi Sevak."""


# ── Request / Response schemas ───────────────────────────────────

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str = Field(..., description="Current user message")
    history: Optional[List[ChatMessage]] = Field(default=[])
    language: Optional[str] = Field(default="en")
    district: Optional[str] = Field(default=None)

class ChatResponse(BaseModel):
    response: str
    language_detected: str
    rag_sources: Optional[List[str]] = None
    mode: Optional[str] = None


# ── Helpers ──────────────────────────────────────────────────────

def build_system_prompt(district: Optional[str], language: str, rag_context: str = "") -> str:
    additions = []
    if district:
        additions.append(f"The user is from {district} district. Provide location-specific advice.")
    if language == "hi":
        additions.append("Respond in Hindi (Devanagari script).")
    elif language == "mr":
        additions.append("Respond in Marathi (Devanagari script).")
    prompt = SYSTEM_PROMPT
    if additions:
        prompt += "\n\nUSER CONTEXT:\n" + "\n".join(additions)
    if rag_context:
        prompt += "\n\n" + rag_context
    return prompt


def to_gemini_contents(history: List[ChatMessage], current_message: str) -> list:
    contents = []
    for msg in history:
        role = "model" if msg.role == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part(text=msg.content)]))
    contents.append(types.Content(role="user", parts=[types.Part(text=current_message)]))
    return contents


def is_gemini_configured() -> bool:
    """Check if Gemini API is available and configured."""
    return GEMINI_AVAILABLE and bool(os.getenv("GEMINI_API_KEY"))


# ══════════════════════════════════════════════════════════════════
#  OFFLINE SMART CHATBOT (No API key needed)
# ══════════════════════════════════════════════════════════════════

# Topic detection patterns
TOPIC_PATTERNS = {
    "greeting": r"\b(hello|hi|hey|namaste|namaskar|नमस्ते|नमस्कार)\b",
    "msp": r"\b(msp|minimum support price|न्यूनतम समर्थन मूल्य|एमएसपी)\b",
    "scheme": r"\b(scheme|yojana|subsidy|pm.?kisan|pmfby|mahadbt|योजना|सब्सिडी|अनुदान)\b",
    "soil": r"\b(soil|mitti|माती|मिट्टी|pH|health|carbon|organic|जमीन|fertility)\b",
    "water": r"\b(water|irrigation|drip|pani|पानी|सिंचन|सिंचाई|watershed|farm.?pond)\b",
    "pest": r"\b(pest|disease|insect|bollworm|armyworm|कीड|रोग|अळी|किड़ा|spray|fungicide)\b",
    "cotton": r"\b(cotton|kapas|कापूस|कपास)\b",
    "soybean": r"\b(soybean|soya|soy|सोयाबीन)\b",
    "sugarcane": r"\b(sugarcane|sugar.?cane|ऊस|गन्ना|us)\b",
    "onion": r"\b(onion|kanda|कांदा|प्याज)\b",
    "rice": r"\b(rice|paddy|bhaat|धान|भात|तांदूळ)\b",
    "wheat": r"\b(wheat|gahu|गहू|गेहूं)\b",
    "crop": r"\b(crop|which crop|best crop|फसल|पीक|season|kharif|rabi)\b",
    "fertilizer": r"\b(fertilizer|khad|खत|खाद|urea|dap|npk)\b",
    "market": r"\b(market|price|sell|mandi|बाजार|भाव|e.?nam)\b",
}

GREETING_RESPONSES = {
    "en": "Namaste! 🙏 I'm KrishiSahayak, your agricultural assistant for Maharashtra farmers. I can help you with:\n\n• **Crop recommendations** for your district\n• **Soil health** and fertilizer advice\n• **Government schemes** (PM-KISAN, PMFBY, MahaDBT)\n• **Pest management** tips\n• **Market prices** and MSP information\n• **Water management** and irrigation\n\nWhat would you like to know?",
    "hi": "नमस्ते! 🙏 मैं कृषिसहायक हूं, महाराष्ट्र के किसानों का कृषि सहायक। मैं आपकी मदद कर सकता हूं:\n\n• **फसल सिफारिश** - कौन सी फसल उगाएं\n• **मिट्टी की सेहत** और खाद की सलाह\n• **सरकारी योजनाएं** (PM-KISAN, PMFBY, MahaDBT)\n• **कीट प्रबंधन** के उपाय\n• **बाजार भाव** और MSP जानकारी\n\nआप क्या जानना चाहते हैं?",
    "mr": "नमस्कार! 🙏 मी कृषीसहायक आहे, महाराष्ट्रातील शेतकऱ्यांचा कृषी सहायक. मी तुम्हाला मदत करू शकतो:\n\n• **पीक शिफारस** - कोणते पीक घ्यावे\n• **जमिनीचे आरोग्य** आणि खतांचा सल्ला\n• **शासकीय योजना** (PM-KISAN, PMFBY, MahaDBT)\n• **कीड व्यवस्थापन** उपाय\n• **बाजारभाव** आणि MSP माहिती\n\nतुम्हाला काय जाणून घ्यायचे आहे?",
}

FALLBACK_RESPONSES = {
    "en": "I found some relevant information from our agricultural knowledge base. Here's what I can tell you:\n\n",
    "hi": "मुझे हमारे कृषि ज्ञान आधार से कुछ संबंधित जानकारी मिली। यह रही:\n\n",
    "mr": "मला आमच्या कृषी ज्ञान आधारातून काही संबंधित माहिती मिळाली. ही पहा:\n\n",
}

NO_MATCH_RESPONSES = {
    "en": "I'm sorry, I don't have specific information on that topic in my knowledge base. Here are things I can help with:\n\n• Crop recommendations for Maharashtra districts\n• Soil testing and health improvement\n• Government schemes (PM-KISAN, PMFBY, MahaDBT)\n• Pest and disease management\n• MSP and market prices\n• Irrigation and water management\n\nTry asking about any of these topics!",
    "hi": "क्षमा करें, इस विषय पर मेरे ज्ञान आधार में विशेष जानकारी नहीं है। मैं इन विषयों में मदद कर सकता हूं:\n\n• महाराष्ट्र जिलों के लिए फसल सिफारिश\n• मिट्टी परीक्षण और सुधार\n• सरकारी योजनाएं\n• कीट और रोग प्रबंधन\n• MSP और बाजार भाव\n\nइनमें से किसी विषय पर पूछें!",
    "mr": "माफ करा, या विषयावर माझ्या ज्ञान आधारात विशेष माहिती नाही. मी या विषयांवर मदत करू शकतो:\n\n• महाराष्ट्र जिल्ह्यांसाठी पीक शिफारस\n• माती परीक्षण आणि सुधारणा\n• शासकीय योजना\n• कीड आणि रोग व्यवस्थापन\n• MSP आणि बाजारभाव\n\nयापैकी कोणत्याही विषयावर विचारा!",
}


def detect_language(text: str) -> str:
    """Detect language from text."""
    devanagari_count = sum(1 for c in text if 0x0900 <= ord(c) <= 0x097F)
    if devanagari_count > len(text) * 0.2:
        # Marathi-specific characters/words
        marathi_markers = ["आहे", "करा", "घ्या", "पीक", "शेत", "माती", "कृषी", "तुम्ह"]
        if any(m in text for m in marathi_markers):
            return "mr"
        return "hi"
    return "en"


def format_rag_response(query: str, language: str, district: Optional[str]) -> tuple:
    """Generate a response using RAG knowledge base (no API key needed)."""
    query_lower = query.lower()

    # Check for greeting
    if re.search(TOPIC_PATTERNS["greeting"], query_lower):
        lang = detect_language(query) if language == "en" else language
        return GREETING_RESPONSES.get(lang, GREETING_RESPONSES["en"]), [], lang

    # Get RAG results
    rag = get_rag()
    if not rag or not rag.is_ready:
        return NO_MATCH_RESPONSES.get(language, NO_MATCH_RESPONSES["en"]), [], language

    docs = rag.retrieve(query, language, top_k=3)
    sources = [d["title"] for d in docs if d.get("relevance", 0) > 0.05]

    if not docs or all(d.get("relevance", 0) < 0.05 for d in docs):
        return NO_MATCH_RESPONSES.get(language, NO_MATCH_RESPONSES["en"]), [], language

    # Build a structured response from retrieved documents
    lang = detect_language(query) if language == "en" else language
    response_parts = [FALLBACK_RESPONSES.get(lang, FALLBACK_RESPONSES["en"])]

    for i, doc in enumerate(docs):
        if doc.get("relevance", 0) < 0.05:
            continue
        title = doc.get("title", "")
        content = doc.get("content", "")

        # Extract the actual content (after title line)
        lines = content.split("\n")
        body = "\n".join(l for l in lines[1:] if l.strip()) if len(lines) > 1 else content

        # Clean and format
        body = body.strip()
        if len(body) > 600:
            # Truncate at sentence boundary
            sentences = body[:600].split(". ")
            body = ". ".join(sentences[:-1]) + "." if len(sentences) > 1 else body[:600] + "..."

        response_parts.append(f"**{title}**\n{body}")

    # Add district-specific tip if available
    if district:
        district_tips = {
            "Nashik": "Nashik is famous for onions and grapes. Consider these high-value crops!",
            "Nagpur": "Nagpur is known for oranges (GI Tag). Vidarbha region is ideal for cotton and soybean.",
            "Pune": "Western Maharashtra (Pune) is excellent for sugarcane, grapes, and vegetables.",
            "Kolhapur": "Kolhapur has rich soil perfect for sugarcane and turmeric.",
            "Aurangabad": "Marathwada region - soybean and cotton are primary Kharif crops here.",
            "Amravati": "Vidarbha region - cotton and soybean dominate. Orange orchards are growing.",
        }
        tip = district_tips.get(district)
        if tip:
            response_parts.append(f"\n📍 **Tip for {district}:** {tip}")

    response_parts.append("\n\n💡 *This response is from KrishiSahayak's agricultural knowledge base.*")

    return "\n\n".join(response_parts), sources, lang


# ══════════════════════════════════════════════════════════════════
#  STREAMING ENDPOINT (works in both modes)
# ══════════════════════════════════════════════════════════════════

@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream chat responses. Uses Gemini if available, otherwise offline RAG."""

    # ── MODE 1: Gemini API (if configured) ───────────────────────
    if is_gemini_configured():
        rag_context = ""
        rag = get_rag()
        if rag and rag.is_ready:
            try:
                rag_context = rag.build_context(request.message, request.language)
            except Exception as e:
                logger.warning(f"RAG retrieval failed: {e}")

        async def gemini_generate():
            try:
                api_key = os.getenv("GEMINI_API_KEY")
                client = genai.Client(api_key=api_key)
                system = build_system_prompt(request.district, request.language, rag_context)
                contents = to_gemini_contents(request.history or [], request.message)
                config = types.GenerateContentConfig(
                    system_instruction=system,
                    max_output_tokens=1024,
                )

                async for chunk in await client.aio.models.generate_content_stream(
                    model=GEMINI_MODEL,
                    contents=contents,
                    config=config,
                ):
                    if chunk.text:
                        yield f"data: {json.dumps({'text': chunk.text, 'done': False})}\n\n"

                yield f"data: {json.dumps({'text': '', 'done': True})}\n\n"

            except Exception as e:
                logger.error(f"Gemini error: {e}. Falling back to offline mode.")
                # Fallback to offline on Gemini failure
                response_text, _, _ = format_rag_response(
                    request.message, request.language, request.district
                )
                yield f"data: {json.dumps({'text': response_text, 'done': False})}\n\n"
                yield f"data: {json.dumps({'text': '', 'done': True})}\n\n"

        return StreamingResponse(
            gemini_generate(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # ── MODE 2: Offline RAG (no API key) ─────────────────────────
    async def offline_generate():
        response_text, sources, lang = format_rag_response(
            request.message, request.language, request.district
        )
        # Simulate streaming by sending in chunks for smooth UI
        words = response_text.split(" ")
        chunk_size = 5
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i:i + chunk_size])
            if i > 0:
                chunk = " " + chunk
            yield f"data: {json.dumps({'text': chunk, 'done': False})}\n\n"

        yield f"data: {json.dumps({'text': '', 'done': True})}\n\n"

    return StreamingResponse(
        offline_generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ══════════════════════════════════════════════════════════════════
#  NON-STREAMING ENDPOINT (works in both modes)
# ══════════════════════════════════════════════════════════════════

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat endpoint. Uses Gemini if available, otherwise offline RAG."""

    # ── MODE 1: Gemini API ───────────────────────────────────────
    if is_gemini_configured():
        rag_context = ""
        rag_sources = []
        rag = get_rag()
        if rag and rag.is_ready:
            try:
                docs = rag.retrieve(request.message, request.language, top_k=3)
                rag_sources = [d["title"] for d in docs if d.get("relevance", 0) > 0.1]
                rag_context = rag.build_context(request.message, request.language)
            except Exception as e:
                logger.warning(f"RAG retrieval failed: {e}")

        try:
            api_key = os.getenv("GEMINI_API_KEY")
            client = genai.Client(api_key=api_key)
            system = build_system_prompt(request.district, request.language, rag_context)
            contents = to_gemini_contents(request.history or [], request.message)
            config = types.GenerateContentConfig(
                system_instruction=system,
                max_output_tokens=1024,
            )

            response = await client.aio.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=config,
            )
            response_text = response.text

            lang = "en"
            if any(0x0900 <= ord(c) <= 0x097F for c in response_text[:50]):
                lang = "mr" if "ा" in response_text[:100] else "hi"

            return ChatResponse(
                response=response_text,
                language_detected=lang,
                rag_sources=rag_sources if rag_sources else None,
                mode="gemini",
            )

        except Exception as e:
            logger.error(f"Gemini failed: {e}. Using offline mode.")
            # Fall through to offline mode

    # ── MODE 2: Offline RAG ──────────────────────────────────────
    response_text, sources, lang = format_rag_response(
        request.message, request.language, request.district
    )
    return ChatResponse(
        response=response_text,
        language_detected=lang,
        rag_sources=sources if sources else None,
        mode="offline",
    )


# ══════════════════════════════════════════════════════════════════
#  SUGGESTIONS ENDPOINT
# ══════════════════════════════════════════════════════════════════

@router.get("/chat/suggestions")
async def get_suggestions(district: Optional[str] = None, language: str = "en"):
    suggestions = {
        "en": [
            "What crop should I grow in my district this season?",
            "How to improve soil health naturally?",
            "What is the current MSP for soybean?",
            "How to prevent cotton bollworm?",
            "Best fertilizer schedule for sugarcane?",
            "Which government schemes can I apply for?",
        ],
        "hi": [
            "इस मौसम में कौन सी फसल उगाएं?",
            "मिट्टी की सेहत कैसे सुधारें?",
            "सोयाबीन का वर्तमान MSP क्या है?",
            "कपास में बोलवर्म से कैसे बचें?",
            "गन्ने के लिए उर्वरक कार्यक्रम?",
            "कौन सी सरकारी योजनाओं के लिए आवेदन कर सकते हैं?",
        ],
        "mr": [
            "या हंगामात कोणते पीक घ्यावे?",
            "जमिनीचे आरोग्य नैसर्गिकरित्या कसे सुधारावे?",
            "सोयाबीनसाठी सध्याचा MSP किती आहे?",
            "कापसातील बोंड अळी कशी रोखावी?",
            "उसासाठी खत वेळापत्रक कोणते?",
            "कोणत्या शासकीय योजनांसाठी अर्ज करता येईल?",
        ]
    }
    lang_key = language if language in suggestions else "en"
    return {"suggestions": suggestions[lang_key], "district": district}


# ══════════════════════════════════════════════════════════════════
#  STATUS ENDPOINT
# ══════════════════════════════════════════════════════════════════

@router.get("/chat/status")
async def chat_status():
    """Check chatbot mode and availability."""
    rag = get_rag()
    return {
        "gemini_configured": is_gemini_configured(),
        "mode": "gemini" if is_gemini_configured() else "offline",
        "rag_ready": rag.is_ready if rag else False,
        "model": GEMINI_MODEL if is_gemini_configured() else "offline-rag",
    }
