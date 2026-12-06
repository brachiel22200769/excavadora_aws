import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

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

# Catálogo real de la excavadora (códigos 1..13)
CATALOGO_COMANDOS: dict[int, str] = {
    1: "AVANZAR",
    2: "RETROCEDER",
    3: "GIRO_IZQUIERDA",
    4: "GIRO_DERECHA",
    5: "SUBIR_BRAZO",
    6: "BAJAR_BRAZO",
    7: "ABRIR_PALA",
    8: "CERRAR_PALA",
    9: "CABINA_IZQUIERDA",
    10: "CABINA_DERECHA",
    11: "LUCES",
    12: "SONIDO",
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
   1 = AVANZAR (avanza, adelante, frente)
   2 = RETROCEDER (retrocede, atrás, reversa)
   3 = GIRO_IZQUIERDA (gira izquierda, voltea izquierda, orugas izquierda)
   4 = GIRO_DERECHA (gira derecha, voltea derecha, orugas derecha)
   5 = SUBIR_BRAZO (sube brazo, levanta brazo, elevar brazo)
   6 = BAJAR_BRAZO (baja brazo, desciende brazo)
   7 = ABRIR_PALA (abre pala, sube pala, descarga, vacía pala)
   8 = CERRAR_PALA (cierra pala, baja pala, recoge, excava)
   9 = CABINA_IZQUIERDA (cabina izquierda, rota cabina izquierda)
   10 = CABINA_DERECHA (cabina derecha, rota cabina derecha)
   11 = LUCES (prende luces, enciende luces, apaga luces, faros)
   12 = SONIDO (claxon, pita, bocina, sonido)
   13 = DETENIDO (detente, para, alto, stop, frena)
3. Rechaza (valido=false, codigo=null, duracion_ms=null) si hay:
   - Silencio, ruido incomprensible o texto vacío.
   - Negaciones ("no avances", "no gires", "no prendas las luces").
   - Múltiples instrucciones en una frase ("avanza y gira", "sube el brazo luego baja").
   - Ambigüedad o acciones fuera del catálogo ("haz algo", "baila", "vuela").
4. duracion_ms: si el usuario indica duración (ej. "2 segundos"), conviértela a milisegundos acotada entre {MIN_SIMULATED_DURATION_MS} y {MAX_SIMULATED_DURATION_MS}. Si no indica duración y valido=true, usa {DEFAULT_SIMULATED_DURATION_MS} (o 0 si codigo=13).
5. Nunca inventes rutas, URLs ni ejecutes acciones. Responde SOLO JSON.
""".strip()