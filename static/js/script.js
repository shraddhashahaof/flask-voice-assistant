const recordButton = document.getElementById('recordButton');
const statusElement = document.getElementById('status');
const spinner = document.getElementById('spinner');
const chatMessages = document.getElementById('chat-messages');
let mediaRecorder, audioChunks = [], isRecording = false, sessionId = null, audioPlayback;

function addMessage(text, sender) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', sender);

    const messageHeader = document.createElement('div');
    messageHeader.classList.add('message-header');

    const iconSpan = document.createElement('span');
    iconSpan.classList.add('message-icon');
    iconSpan.textContent = sender === 'user' ? '👤' : '🤖';

    const senderStrong = document.createElement('strong');
    senderStrong.textContent = sender === 'user' ? 'You' : 'Assistant';

    messageHeader.appendChild(iconSpan);
    messageHeader.appendChild(senderStrong);

    const messageSpan = document.createElement('span');
    messageSpan.textContent = text;
    
    messageDiv.appendChild(messageHeader);
    messageDiv.appendChild(messageSpan);

    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function toggleRecording() {
    if (isRecording) {
        mediaRecorder.stop();
    } else {
        if (audioPlayback && !audioPlayback.paused) audioPlayback.pause();
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm;codecs=opus' });
            mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
            
            mediaRecorder.onstart = () => {
                isRecording = true;
                recordButton.classList.add('recording');
                statusElement.textContent = 'Listening...';
                spinner.style.display = 'none';
            };

            mediaRecorder.onstop = () => {
                isRecording = false;
                recordButton.classList.remove('recording');
                statusElement.textContent = 'Processing...';
                spinner.style.display = 'block';
                sendAudioToServer();
                stream.getTracks().forEach(track => track.stop());
            };
            mediaRecorder.start();

        } catch (err) {
            statusElement.textContent = 'Microphone access denied.';
            spinner.style.display = 'none';
            console.error(err);
        }
    }
}

async function sendAudioToServer() {
    const audioBlob = new Blob(audioChunks, { type: 'audio/webm;codecs=opus' });
    audioChunks = [];
    const formData = new FormData();
    formData.append('audio_data', audioBlob);
    if (sessionId) formData.append('session_id', sessionId);

    try {
        const response = await fetch('/chat', { method: 'POST', body: formData });
        const data = await response.json();
        if (!response.ok) throw new Error(data.assistant_text || 'Server error');
        
        sessionId = data.session_id;
        if (data.user_text) addMessage(data.user_text, 'user');
        addMessage(data.assistant_text, 'assistant');
        
        if (data.assistant_audio_b64) {
            audioPlayback = new Audio(`data:audio/mp3;base64,${data.assistant_audio_b64}`);
            statusElement.textContent = 'Playing response...';
            spinner.style.display = 'block';
            await audioPlayback.play();
            audioPlayback.onended = () => {
                statusElement.textContent = 'Click to speak';
                spinner.style.display = 'none';
            };
        } else {
            statusElement.textContent = 'Click to speak';
            spinner.style.display = 'none';
        }
    } catch (err) {
        addMessage(err.message, 'assistant');
        statusElement.textContent = 'Click to speak';
        spinner.style.display = 'none';
        console.error(err);
    }
}
recordButton.addEventListener('click', toggleRecording);