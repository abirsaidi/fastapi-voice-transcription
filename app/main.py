"""
Application principale FastAPI
Configure les routes et le middleware
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.routes import api
import os

# Configurer FFmpeg pour pydub
os.environ["FFMPEG_BINARY"] = r"C:\ffmpeg\bin\ffmpeg.exe"  # Windows
# Pour Linux/Mac: export FFMPEG_BINARY=/usr/bin/ffmpeg

app = FastAPI(
    title="API de Transcription Vocale",
    description="Transcription multi-langues avec Whisper et fallback Google",
    version="2.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes API
app.include_router(api.router, prefix="/api")

# Servir l'interface
app.mount("/", StaticFiles(directory="app/static", html=True), name="static")

@app.on_event("startup")
async def startup():
    """Démarrage de l'application"""
    print(" API de transcription vocale démarrée")
    print(" Endpoints disponibles:")
    print("   POST /api/transcribe/file")
    print("   POST /api/transcribe/microphone")
    print("   GET  /api/languages")
    print("   GET  /api/health")