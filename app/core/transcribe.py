"""
Service de transcription utilisant AudioProcessor
Gère les différentes sources (fichier, YouTube, microphone)
"""
from app.utils.audio_utils import AudioProcessor
import os
from fastapi import UploadFile

class TranscriptionService:
    """Service principal pour la transcription"""
    
    def __init__(self):
        self.processor = AudioProcessor()
    
    async def transcribe_file(self, file: UploadFile, language: str = "auto", translate: bool = False) -> dict:
        """Transcrit un fichier uploadé"""
        temp_path = None
        try:
            print(f" Transcription fichier: {file.filename}")
            print(f" Langue: {language}, Traduction: {translate}")
            
            # Traitement du fichier
            temp_path = self.processor.process_uploaded_file(file)
            
            # Vérification
            file_size = os.path.getsize(temp_path)
            print(f"Taille: {file_size} bytes")
            
            if file_size < 1024:
                raise Exception("Fichier audio trop petit")
            
            # Transcription
            result = self.processor.transcribe_audio(temp_path, language, translate)
            
            if result["success"]:
                result.update({
                    "source": "file",
                    "filename": file.filename,
                })
            
            return result
            
        except Exception as e:
            print(f" Erreur: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "method": "none"
            }
        finally:
            if temp_path and os.path.exists(temp_path):
                self.processor.cleanup_temp_files(temp_path)
    
    def transcribe_microphone(self, duration: int = 10, language: str = "auto", translate: bool = False) -> dict:
        """Transcrit depuis le microphone"""
        audio_path = None
        try:
            print(f" Transcription microphone ({duration}s)")
            print(f" Langue: {language}, Traduction: {translate}")
            
            # Enregistrement
            audio_path = self.processor.record_from_microphone(duration)
            
            # Vérification
            if not os.path.exists(audio_path):
                raise Exception("Échec enregistrement")
            
            # Transcription
            result = self.processor.transcribe_audio(audio_path, language, translate)
            
            if result["success"]:
                result.update({
                    "source": "microphone",
                    "duration": duration,
                })
            
            return result
            
        except Exception as e:
            print(f" Erreur microphone: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "method": "none"
            }
        finally:
            if audio_path and os.path.exists(audio_path):
                self.processor.cleanup_temp_files(audio_path)
    
    def get_supported_languages(self) -> dict:
        """Retourne les langues supportées"""
        return {
            "success": True,
            "languages": self.processor.supported_languages,
            "note": "La traduction est uniquement vers l'anglais"
        }