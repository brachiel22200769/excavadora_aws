import json
from google import genai
from google.genai import types
from groq import Groq

from app.voice.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GROQ_API_KEY,
    GROQ_CHAT_MODEL,
    SYSTEM_PROMPT,
)
from app.voice.schemas import AIProposalRaw


def _parse_raw_json(text: str) -> AIProposalRaw:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    data = json.loads(cleaned)
    return AIProposalRaw.model_validate(data)


def interpretar_texto_gemini(texto: str) -> AIProposalRaw:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY no configurada en el servidor.")
    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"Orden de voz transcrita: {texto}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.0,
        ),
    )
    return _parse_raw_json(response.text)


def interpretar_texto_groq(texto: str) -> AIProposalRaw:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY no configurada en el servidor.")
    client = Groq(api_key=GROQ_API_KEY)
    completion = client.chat.completions.create(
        model=GROQ_CHAT_MODEL,
        temperature=0.0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Orden de voz transcrita: {texto}"},
        ],
    )
    return _parse_raw_json(completion.choices[0].message.content)