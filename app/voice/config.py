import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_WHISPER_MODEL = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo").strip()
GROQ_CHAT_MODEL = os.getenv("GROQ_CHAT_MODEL", "llama-3.3-70b-versatile").strip()

VOICE_WAKE_WORD = os.getenv("VOICE_WAKE_WORD", "dora").strip().lower()
VOICE_MAX_AUDIO_BYTES = int(os.getenv("VOICE_MAX_AUDIO_BYTES", str(2 * 1024 * 1024)))
VOICE_MAX_DURATION_SEC = float(os.getenv("VOICE_MAX_DURATION_SEC", "8"))
VOICE_RATE_LIMIT_PER_MIN = int(os.getenv("VOICE_RATE_LIMIT_PER_MIN", "12"))
VOICE_PROVIDER_TIMEOUT_SEC = float(os.getenv("VOICE_PROVIDER_TIMEOUT_SEC", "25"))

MIN_SIMULATED_DURATION_MS = 500
MAX_SIMULATED_DURATION_MS = 5000
DEFAULT_SIMULATED_DURATION_MS = 1500

ALLOWED_AUDIO_MIMES = {
    "audio/webm",
    "audio/ogg",
    "audio/mp4",
    "audio/x-m4a",
    "audio/m4a",
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
}

# Catálogo real de la excavadora (Unidad #1, códigos 1..13)
CATALOGO_COMANDOS: dict[int, str] = {
    1: "GIRANDO IZQUIERDA",
    2: "AVANZANDO",
    3: "RETROCEDIENDO",
    4: "GIRANDO DERECHA",
    5: "SONIDO",
    6: "ON/OFF",
    7: "LUZ",
    8: "MODO DEMO",
    9: "BRAZO IZQUIERDA",
    10: "GARRA ARRIBA",
    11: "GARRA ABAJO",
    12: "BRAZO DERECHA",
    13: "DETENIDO",
}

SYSTEM_PROMPT = f"""
Eres un intérprete estricto de comandos de voz en español para una excavadora IoT.
Tu ÚNICA tarea es analizar la orden de voz y devolver un objeto JSON válido con exactamente estas claves:
{{
  "valido": boolean,
  "transcripcion": string,
  "codigo": integer o null,
  "duracion_ms": integer o null,
  "motivo": string
}}

REGLAS OBLIGATORIAS:
1. Palabra clave de activación obligatoria: "{VOICE_WAKE_WORD}". Si la persona NO menciona "{VOICE_WAKE_WORD}", devuelve valido=false, codigo=null, duracion_ms=null y motivo="No se detectó la palabra clave '{VOICE_WAKE_WORD}'".
2. Catálogo permitido de códigos (NO inventes otros códigos):
   1 = GIRANDO IZQUIERDA (gira a la izquierda, voltea izquierda, izquierda)
   2 = AVANZANDO (avanza, adelante, frente, camina)
   3 = RETROCEDIENDO (retrocede, atrás, reversa)
   4 = GIRANDO DERECHA (gira a la derecha, voltea derecha, derecha)
   5 = SONIDO (claxon, pita, bocina, sonido)
   6 = ON/OFF (enciende, apaga, encendido, prender excavadora, apagar excavadora)
   7 = LUZ (luces, prende luces, enciende luces, apaga luces, faros)
   8 = MODO DEMO (demo, modo demo, demostración)
   9 = BRAZO IZQUIERDA (brazo izquierda, brazo izq, gira brazo izquierda, cabina izquierda)
   10 = GARRA ARRIBA (sube garra, garra arriba, abre pala, levanta garra, sube pala)
   11 = GARRA ABAJO (baja garra, garra abajo, cierra pala, desciende garra, baja pala)
   12 = BRAZO DERECHA (brazo derecha, brazo der, gira brazo derecha, cabina derecha)
   13 = DETENIDO (detente, para, alto, stop, frena, detener)
3. Rechaza (valido=false, codigo=null, duracion_ms=null) si hay:
   - Silencio, ruido incomprensible o texto vacío.
   - Negaciones ("no avances", "no gires", "no prendas las luces").
   - Múltiples instrucciones en una frase ("avanza y gira", "sube la garra luego baja").
   - Ambigüedad o acciones fuera del catálogo ("haz algo", "baila", "vuela").
4. duracion_ms: si el usuario indica duración (ej. "2 segundos"), conviértela a milisegundos acotada entre {MIN_SIMULATED_DURATION_MS} y {MAX_SIMULATED_DURATION_MS}. Si no indica duración y valido=true, usa {DEFAULT_SIMULATED_DURATION_MS} (o 0 si codigo es 5, 6, 7, 8 o 13).
5. Nunca inventes rutas, URLs ni ejecutes acciones. Responde SOLO JSON.
""".strip()