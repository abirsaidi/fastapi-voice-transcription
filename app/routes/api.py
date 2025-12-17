"""
API FastAPI pour la transcription vocale
Endpoints pour fichier, YouTube et microphone
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.core.transcribe import TranscriptionService
from fastapi.responses import JSONResponse

router = APIRouter()
service = TranscriptionService()

@router.post("/transcribe/file")
async def transcribe_file(
    file: UploadFile = File(...),
    language: str = Form("auto"),
    translate: bool = Form(False)  # Désactivé par défaut
):
    """Transcrit un fichier audio/vidéo"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Aucun fichier fourni")
    
    # Validation
    if language != "auto" and language not in service.processor.supported_languages:
        raise HTTPException(status_code=400, detail=f"Langue non supportée: {language}")
    
    print(f" Requête fichier - Traduction: {translate}")
    
    # Appel au service
    result = await service.transcribe_file(file, language, translate)
    
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "Erreur inconnue"))
    
    return JSONResponse(content=result)

@router.post("/transcribe/microphone")
async def transcribe_microphone(
    duration: int = Form(10),
    language: str = Form("auto"),
    translate: bool = Form(False)  # Désactivé par défaut
):
    """Transcrit depuis le microphone"""
    if duration < 1:
        raise HTTPException(status_code=400, detail="Durée min: 1 seconde")
    
    # Validation langue
    if language != "auto" and language not in service.processor.supported_languages:
        raise HTTPException(status_code=400, detail=f"Langue non supportée: {language}")
    
    print(f"📨 Requête microphone - Traduction: {translate}")
    
    # Appel au service
    result = service.transcribe_microphone(duration, language, translate)
    
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "Erreur inconnue"))
    
    return JSONResponse(content=result)

@router.get("/languages")
async def get_languages():
    """Liste des langues supportées"""
    result = service.get_supported_languages()
    return JSONResponse(content=result)

@router.get("/health")
async def health_check():
    """Health check de l'API"""
    return {"status": "healthy", "service": "transcription_api"}