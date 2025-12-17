// Variables globales
let currentTab = 0;
let mediaRecorder;
let audioChunks = [];
let isRecording = false;
let recordingStartTime;
let timerInterval;
let currentTranscription = "";
let currentResult = null;

// Initialisation
document.addEventListener('DOMContentLoaded', function() {
    // Pas de configuration spécifique nécessaire
});

// Changer d'onglet
function showTab(index) {
    if (isRecording && index !== 1) {
        stopRecording();
    }
    
    // Mettre à jour les onglets
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    
    // Index ajusté car il n'y a plus que 2 onglets (0: fichier, 1: microphone)
    const tabId = index === 0 ? 'tab1' : 'tab2';
    document.getElementById(tabId).classList.add('active');
    document.querySelectorAll('.tab-btn')[index].classList.add('active');
    currentTab = index;
    
    updateStatus("Prêt", "info");
}

// Mettre à jour le statut
function updateStatus(message, type = "info") {
    const statusDiv = document.getElementById('resultStatus');
    let color = "#17a2b8";
    if (type === "success") color = "#28a745";
    if (type === "error") color = "#dc3545";
    if (type === "warning") color = "#ffc107";
    
    statusDiv.innerHTML = `
        <div style="padding: 10px; background: ${color}15; border-left: 4px solid ${color}; border-radius: 5px; color: ${color};">
            <i class="fas fa-info-circle"></i> ${message}
        </div>
    `;
}

// Mettre à jour info méthode
function updateMethodInfo(method) {
    const infoDiv = document.getElementById('methodInfo');
    let html = "";
    
    switch(method) {
        case "whisper":
            html = '<i class="fas fa-robot"></i> Transcrite avec Whisper (OpenAI)';
            break;
        case "whisper_translate":
            html = '<i class="fas fa-globe"></i> Traduite avec Whisper vers l\'anglais';
            break;
    }
    
    if (html) {
        infoDiv.innerHTML = html;
        infoDiv.style.display = 'block';
    } else {
        infoDiv.style.display = 'none';
    }
}

// Transcription fichier
async function transcribeFile() {
    const fileInput = document.getElementById('fileInput');
    if (!fileInput.files[0]) {
        updateStatus("Sélectionnez un fichier", "error");
        return;
    }
    
    const language = document.getElementById('languageSelect').value;
    const translate = document.getElementById('translateCheckbox').checked;
    
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    formData.append('language', language);
    formData.append('translate', translate);
    
    // UI
    const btn = document.getElementById('fileBtn');
    const originalText = btn.innerHTML;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Traitement...';
    btn.disabled = true;
    
    updateStatus("Traitement du fichier...", "info");
    updateResult("⏳ Analyse en cours...", "loading");
    
    try {
        const response = await fetch('/api/transcribe/file', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        processResult(result);
        
    } catch (error) {
        updateStatus("Erreur réseau: " + error.message, "error");
        updateResult("❌ Erreur de connexion", "error");
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

// Enregistrement microphone
async function startRecording() {
    try {
        // Mettre à jour le message
        const recordingMessage = document.getElementById('recordingMessage');
        recordingMessage.textContent = "Enregistrement illimité - Cliquez sur Arrêter quand vous avez fini";
        
        // Demander l'accès au microphone
        const stream = await navigator.mediaDevices.getUserMedia({ 
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                sampleRate: 16000,
                channelCount: 1
            }
        });
        
        // Configurer MediaRecorder
        mediaRecorder = new MediaRecorder(stream);
        audioChunks = [];
        
        mediaRecorder.addEventListener("dataavailable", event => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        });
        
        mediaRecorder.addEventListener("stop", () => {
            const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
            stream.getTracks().forEach(track => track.stop());
            // Sauvegarder l'audio automatiquement
            saveAudioToDisk(audioBlob);
            
            // Ensuite, envoyer pour transcription
            sendAudioForTranscription(audioBlob);
        });
        
        // Démarrer l'enregistrement
        mediaRecorder.start();
        isRecording = true;

        // Générer un nom de fichier unique
        currentAudioFilename = generateFilename();
        
        // Mettre à jour l'interface
        document.getElementById('startBtn').disabled = true;
        document.getElementById('stopBtn').disabled = false;
        document.getElementById('recordingStatus').classList.add('recording');
        
        // Timer pour affichage
        recordingStartTime = Date.now();
        updateRecordingTimer();
        timerInterval = setInterval(updateRecordingTimer, 1000);
        
        updateStatus("Enregistrement illimité démarré", "info");
        
    } catch (error) {
        updateStatus("Erreur microphone: " + error.message, "error");
    }
}

function stopRecording() {
    if (mediaRecorder && isRecording) {
        mediaRecorder.stop();
        isRecording = false;
        
        // Réactiver les contrôles
        document.getElementById('startBtn').disabled = false;
        document.getElementById('stopBtn').disabled = true;
        document.getElementById('recordingStatus').classList.remove('recording');
        
        clearInterval(timerInterval);
        
        updateStatus("Traitement de l'audio...", "info");
        updateResult("⏳ Traitement de l'enregistrement...", "loading");
    }
}

// Fonction pour sauvegarder l'audio sur le disque
function saveAudioToDisk(audioBlob) {
    try {
        // Créer un objet URL pour le blob audio
        const audioUrl = URL.createObjectURL(audioBlob);
        
        // Créer un élément d'ancre invisible pour le téléchargement
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = audioUrl;
        a.download = currentAudioFilename;
        
        // Ajouter au DOM, déclencher le téléchargement, et nettoyer
        document.body.appendChild(a);
        a.click();
        
        // Nettoyer
        setTimeout(() => {
            document.body.removeChild(a);
            URL.revokeObjectURL(audioUrl);
            console.log(`Audio sauvegardé: ${currentAudioFilename}`);
            
            // AJOUT optionnel: Afficher un message de confirmation
            updateStatus(`Audio sauvegardé: ${currentAudioFilename}`, "success");
        }, 100);
        
    } catch (error) {
        console.error("Erreur lors de la sauvegarde audio:", error);
        updateStatus("Erreur sauvegarde audio", "error");
    }
}

// Fonction pour générer un nom de fichier unique avec timestamp
function generateFilename() {
    const now = new Date();
    const timestamp = now.toISOString()
        .replace(/[:.]/g, '-')
        .replace('T', '_')
        .slice(0, 19); // Format: YYYY-MM-DD_HH-MM-SS
    
    return `enregistrement_${timestamp}.webm`;
}

function updateRecordingTimer() {
    if (!isRecording) return;
    
    const elapsed = Date.now() - recordingStartTime;
    const seconds = Math.floor(elapsed / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const remainingMinutes = minutes % 60;
    const remainingSeconds = seconds % 60;
    
    // Format HH:MM:SS ou MM:SS selon la durée
    let timeString;
    if (hours > 0) {
        timeString = `${hours.toString().padStart(2, '0')}:${remainingMinutes.toString().padStart(2, '0')}:${remainingSeconds.toString().padStart(2, '0')}`;
    } else {
        timeString = `${minutes.toString().padStart(2, '0')}:${remainingSeconds.toString().padStart(2, '0')}`;
    }
    
    document.getElementById('recordingTime').textContent = timeString;
}

async function sendAudioForTranscription(audioBlob) {
    const language = document.getElementById('languageSelect').value;
    const translate = document.getElementById('translateCheckbox').checked;
    
    // Utiliser FormData pour envoyer le fichier audio
    const formData = new FormData();
    const audioFile = new File([audioBlob], "recording.webm", { type: "audio/webm" });
    formData.append('file', audioFile);
    formData.append('language', language);
    formData.append('translate', translate);
    
    // Utiliser l'endpoint fichier
    try {
        const response = await fetch('/api/transcribe/file', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        processResult(result);
        
    } catch (error) {
        updateStatus("Erreur transcription: " + error.message, "error");
        updateResult("❌ Erreur de traitement", "error");
    }
}

// Traiter le résultat
function processResult(result) {
    currentResult = result;
    currentTranscription = result.success ? result.text : "";
    
    if (result.success) {
        let statusMsg = "Transcription réussie!";
        if (result.translated) {
            statusMsg = "Traduction réussie vers l'anglais!";
        }
        updateStatus(statusMsg, "success");
        updateMethodInfo(result.method);
        updateResult(formatText(result.text), "success");
    } else {
        updateStatus("Erreur: " + (result.error || "Inconnue"), "error");
        updateResult("❌ " + (result.error || "Erreur inconnue"), "error");
    }
}

// Formater le texte
function formatText(text) {
    if (!text) return "";
    return text
        .replace(/\.\s+/g, '.\n\n')
        .replace(/\?\s+/g, '?\n\n')
        .replace(/!\s+/g, '!\n\n')
        .split('\n\n')
        .map(p => `<p>${p}</p>`)
        .join('');
}

// Mettre à jour le résultat
function updateResult(content, type = "info") {
    const resultDiv = document.getElementById('result');
    resultDiv.innerHTML = content;
    resultDiv.className = type === "success" ? "result-success" : 
                        type === "error" ? "result-error" : 
                        type === "loading" ? "result-loading" : "";
}

// Copier le texte
function copyText() {
    if (!currentTranscription) {
        updateStatus("Aucun texte à copier", "warning");
        return;
    }
    
    navigator.clipboard.writeText(currentTranscription)
        .then(() => {
            updateStatus("Texte copié!", "success");
        })
        .catch(err => {
            updateStatus("Erreur copie: " + err.message, "error");
        });
}

// Sauvegarder le texte
function saveTranscription() {
    if (!currentTranscription || !currentResult) {
        updateStatus("Aucune transcription à sauvegarder", "warning");
        return;
    }
    
    const now = new Date();
    const source = currentTab === 0 ? "fichier" : "microphone";
    const fileName = `transcription_${source}_${now.getTime()}.txt`;
    
    let metadata = `=== TRANSCRIPTION ===\n`;
    metadata += `Date: ${now.toLocaleDateString('fr-FR')}\n`;
    metadata += `Heure: ${now.toLocaleTimeString('fr-FR')}\n`;
    metadata += `Source: ${source}\n`;
    metadata += `Langue: ${currentResult.language}\n`;
    metadata += `Méthode: ${currentResult.method}\n`;
    if (currentResult.translated) metadata += `Traduction: Oui (vers anglais)\n`;
    metadata += `====================\n\n`;
    
    const content = metadata + currentTranscription;
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = fileName;
    a.click();
    URL.revokeObjectURL(url);
    
    updateStatus("Fichier téléchargé", "success");
}