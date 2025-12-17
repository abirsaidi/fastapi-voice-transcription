"""
Module de traitement audio pour la transcription vocale
Utilise Whisper pour la transcription
"""
import os
import tempfile
from pydub import AudioSegment
import whisper
import subprocess
from fastapi import UploadFile

class AudioProcessor:
    """Classe principale pour le traitement audio"""
    
    def __init__(self):
        """Initialise les modèles et configurations"""
        # Charger le modèle Whisper (base = léger et rapide)
        self.model = whisper.load_model("base")

        # Langues supportées par Whisper
        self.supported_languages = {
            "fr": "français",
            "en": "anglais",
            "es": "espagnol", 
            "de": "allemand",
            "it": "italien",
            "pt": "portugais",
            "ar": "arabe",
            "zh": "chinois",
            "ja": "japonais",
            "ru": "russe",
            "hi": "hindi",
            "nl": "néerlandais",
            "tr": "turc",
            "ko": "coréen",
        }
        
    def detect_language(self, audio_path: str) -> str:
        """Détecte automatiquement la langue de l'audio avec Whisper"""
        try:
            audio = whisper.load_audio(audio_path)
            audio = whisper.pad_or_trim(audio)
            mel = whisper.log_mel_spectrogram(audio).to(self.model.device)
            
            _, probs = self.model.detect_language(mel)
            detected_lang = max(probs, key=probs.get)
            
            print(f"Langue détectée: {detected_lang}")
            return detected_lang
        except Exception as e:
            print(f" Erreur détection langue: {e}")
            return None
    
    def transcribe_with_whisper(self, audio_path: str, language: str = None) -> str:
        """Transcription principale avec Whisper (très précis)"""
        try:
            print(f"🎤 Transcription avec Whisper...")
            
            # Auto-détection si pas de langue spécifiée
            if language is None or language == "auto":
                detected_lang = self.detect_language(audio_path)
                language = detected_lang if detected_lang else None
            
            print(f"🌐 Langue: {language if language else 'auto-détection'}")
            
            # Paramètres optimisés pour précision
            result = self.model.transcribe(
                audio_path,
                language=language,
                task="transcribe",
                fp16=False,
                verbose=False,  # Désactiver les logs verbeux
                temperature=0.0,  # Plus déterministe
                best_of=5,  # Meilleur parmi 5 essais
                beam_size=5,  # Taille du beam search
                patience=1.0  # Patience pour beam search
            )
            
            print(f" Transcription réussie: {len(result['text'])} caractères")
            return result["text"]
        except Exception as e:
            print(f"Erreur Whisper: {e}")
            raise
    
    def translate_with_whisper(self, audio_path: str) -> str:
        """Traduction vers l'anglais avec Whisper"""
        try:
            print(f"🌍 Traduction vers l'anglais...")
            
            # Whisper ne traduit QUE vers l'anglais
            result = self.model.transcribe(
                audio_path,
                task="translate",  # Mode traduction
                language="en",  # Toujours vers l'anglais
                fp16=False,
                verbose=False,
                temperature=0.0,
                best_of=5,
                beam_size=5
            )
            
            print(f"Traduction réussie: {len(result['text'])} caractères")
            return result["text"]
        except Exception as e:
            print(f"Erreur traduction: {e}")
            raise
        
    def transcribe_audio(self, audio_path: str, language: str = None, translate: bool = False) -> dict:
        """Transcription principale avec fallback automatique"""
        result = {
            "success": False, 
            "method": "none", 
            "text": "", 
            "language": language if language else "auto",
            "translated": translate
        }
        
        try:
            if translate:
                # Mode traduction vers l'anglais
                print(" Mode traduction activé")
                text = self.translate_with_whisper(audio_path)
                result.update({
                    "success": True,
                    "method": "whisper_translate",
                    "text": text,
                    "language": "en",  # Toujours anglais pour la traduction
                })
            else:
                # Mode transcription
                print("🔄 Mode transcription activé")
                text = self.transcribe_with_whisper(audio_path, language)
                result.update({
                    "success": True,
                    "method": "whisper",
                    "text": text,
                    "language": language if language else "auto",
                })
                
        except Exception as whisper_error:
            print(f" Whisper a échoué: {whisper_error}")
            
            # Fallback vers SpeechRecognition
            try:
                sr_lang = "en-US" if translate else "fr-FR"  # Anglais pour traduction
                if language and language in self.sr_languages and not translate:
                    sr_lang = self.sr_languages[language]
                
                text = self.transcribe_with_speechrecognition(audio_path, sr_lang)
                result.update({
                    "success": True,
                    "method": "speechrecognition",
                    "text": text,
                    "language": sr_lang,
                    "warning": f"Whisper échoué, fallback Google"
                })
                
            except Exception as sr_error:
                print(f" Fallback échoué: {sr_error}")
                result.update({
                    "success": False,
                    "error": f"Échec des deux méthodes",
                    "method": "both_failed"
                })
        
        return result
    
    def _convert_to_wav_simple(self, input_path: str) -> str:
        """Conversion simple en WAV"""
        try:
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"Fichier introuvable: {input_path}")
            
            wav_path = os.path.splitext(input_path)[0] + '.wav'
            
            # Conversion minimale
            cmd = [
                'ffmpeg',
                '-i', input_path,
                '-ac', '1',
                '-ar', '16000',
                '-y',
                wav_path
            ]
            
            subprocess.run(cmd, capture_output=True, text=True)
            
            if os.path.exists(wav_path):
                os.remove(input_path)  # Supprimer l'original
                return wav_path
            else:
                raise Exception("Conversion échouée")
                
        except Exception as e:
            print(f" Erreur conversion: {e}")
            raise
    
    def convert_to_wav(self, input_path: str) -> str:
        """Convertit un fichier audio en WAV"""
        try:
            print(f"🎵 Conversion en WAV: {input_path}")
            
            audio = AudioSegment.from_file(input_path)
            wav_path = os.path.splitext(input_path)[0] + '.wav'
            
            # Conversion avec paramètres optimaux
            audio.export(
                wav_path, 
                format="wav",
                parameters=["-ac", "1", "-ar", "16000"]
            )
            
            print(f" Conversion réussie")
            return wav_path
            
        except Exception as e:
            print(f" Erreur pydub: {e}")
            return self._convert_to_wav_simple(input_path)
    
    def process_uploaded_file(self, file: UploadFile) -> str:
        """Traite un fichier uploadé"""
        try:
            # Créer fichier temporaire
            file_ext = os.path.splitext(file.filename)[1] or '.tmp'
            with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
                content = file.file.read()
                tmp_file.write(content)
                temp_path = tmp_file.name
            
            print(f" Fichier uploadé: {temp_path}")
            
            # Convertir en WAV
            wav_path = self.convert_to_wav(temp_path)
            
            # Nettoyer
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            return wav_path
            
        except Exception as e:
            print(f" Erreur traitement fichier: {e}")
            raise
    
    def record_from_microphone(self, duration: int = 10) -> str:
        """Enregistrement depuis le microphone avec haute précision"""
        try:
            import pyaudio
            import wave
            
            # Paramètres optimisés pour reconnaissance vocale
            CHUNK = 1024
            FORMAT = pyaudio.paInt16
            CHANNELS = 1  # Mono = meilleure reconnaissance
            RATE = 16000  # 16kHz = standard reconnaissance
            RECORD_SECONDS = duration
            
            print(f"🎤 Enregistrement ({duration}s, {RATE}Hz)")
            
            # Fichier temporaire
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
            temp_path = temp_file.name
            temp_file.close()
            
            p = pyaudio.PyAudio()
            
            # Stream avec paramètres optimisés
            stream = p.open(
                format=FORMAT,
                channels=CHANNELS,
                rate=RATE,
                input=True,
                frames_per_buffer=CHUNK,
                input_device_index=None
            )
            
            print(" Enregistrement...")
            frames = []
            
            # Enregistrement
            for i in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
                data = stream.read(CHUNK, exception_on_overflow=False)
                frames.append(data)
            
            print("⏹ Enregistrement terminé")
            
            stream.stop_stream()
            stream.close()
            p.terminate()
            
            # Sauvegarde WAV
            wf = wave.open(temp_path, 'wb')
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(p.get_sample_size(FORMAT))
            wf.setframerate(RATE)
            wf.writeframes(b''.join(frames))
            wf.close()
            
            print(f" Audio enregistré: {temp_path}")
            return temp_path
            
        except ImportError:
            raise Exception("PyAudio requis pour l'enregistrement")
        except Exception as e:
            print(f" Erreur enregistrement: {e}")
            raise
    
    def cleanup_temp_files(self, *file_paths):
        """Nettoie les fichiers temporaires"""
        for file_path in file_paths:
            try:
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
                    print(f" Fichier nettoyé: {file_path}")
            except Exception as e:
                print(f"Erreur nettoyage: {e}")