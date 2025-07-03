import os
import base64
import uuid

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

import vertexai
from vertexai.generative_models import GenerativeModel

from google.cloud import texttospeech
from google.cloud import speech

# --- Initial Setup and Configuration ---
load_dotenv()
app = Flask(__name__)

# In-memory storage for conversation history
sessions = {}

SYSTEM_PROMPT = """
You are a helpful and friendly voice assistant.
Keep your answers concise and to the point, usually one or two sentences.
Do not use any Markdown formatting like bolding, italics, or lists. All responses must be in plain text.
"""

try:
    project_id = os.environ["GOOGLE_CLOUD_PROJECT"]
    location = os.environ["GOOGLE_CLOUD_LOCATION"]
    vertexai.init(project=project_id, location=location)
    GEMINI_MODEL = GenerativeModel(
        'gemini-2.0-flash',
        system_instruction=SYSTEM_PROMPT
    )
    print(f"✅ Vertex AI initialized successfully for project '{project_id}' in '{location}'.")
except Exception as e:
    print(f"❌ Error initializing Vertex AI: {e}")
    print("👉 Please ensure your .env file is correct and you have run 'gcloud auth application-default login'.")
    GEMINI_MODEL = None

# Configure Google Cloud clients for Speech-to-Text and Text-to-Speech
try:
    speech_client = speech.SpeechClient()
    tts_client = texttospeech.TextToSpeechClient()
    print("✅ Google Cloud Speech and TTS clients initialized successfully.")
except Exception as e:
    print(f"❌ Error initializing Google Cloud clients: {e}")
    print("👉 Please ensure the APIs are enabled and you have run 'gcloud auth application-default login'.")
    speech_client = None
    tts_client = None

# --- Flask Routes ---

@app.route('/')
def index():
    """Renders the main chat page."""
    return render_template('index.html')


@app.route('/chat', methods=['POST'])
def chat():
    """Handles the voice interaction logic."""
    if not GEMINI_MODEL or not speech_client or not tts_client:
        return jsonify({
            "error": "Server-side configuration issue.",
            "assistant_text": "I'm sorry, the server is not configured correctly. Please check the server logs."
        }), 500

    try:
        session_id = request.form.get('session_id')
        if not session_id or session_id not in sessions:
            session_id = str(uuid.uuid4())
            sessions[session_id] = GEMINI_MODEL.start_chat()

        chat_session = sessions[session_id]
        audio_file = request.files['audio_data']

        # Part 1: Speech-to-Text (STT)
        audio_content = audio_file.read()
        stt_audio = speech.RecognitionAudio(content=audio_content)
        stt_config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.WEBM_OPUS,
            sample_rate_hertz=48000,
            language_code="en-US",
        )
        stt_response = speech_client.recognize(config=stt_config, audio=stt_audio)

        user_text = ""
        if stt_response.results and stt_response.results[0].alternatives:
             user_text = stt_response.results[0].alternatives[0].transcript

        if not user_text.strip():
            return jsonify({
                "assistant_text": "I didn't quite catch that. Please try speaking again.",
                "session_id": session_id,
            }), 200
        
        print(f"[{session_id}] User said: {user_text}")

        # Part 2: Get Gemini Response
        model_response = chat_session.send_message(user_text)
        assistant_text = model_response.text
        print(f"[{session_id}] Assistant said: {assistant_text}")

        # Part 3: Text-to-Speech (TTS)
        synthesis_input = texttospeech.SynthesisInput(text=assistant_text)
        voice = texttospeech.VoiceSelectionParams(
            language_code="en-US", ssml_gender=texttospeech.SsmlVoiceGender.NEUTRAL
        )
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3
        )
        tts_response = tts_client.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )
        assistant_audio_b64 = base64.b64encode(tts_response.audio_content).decode('utf-8')

        # Part 4: Send Response to Frontend
        return jsonify({
            "user_text": user_text,
            "assistant_text": assistant_text,
            "assistant_audio_b64": assistant_audio_b64,
            "session_id": session_id,
        })

    except Exception as e:
        print(f"An error occurred in /chat: {e}")
        return jsonify({
            "error": "An internal error occurred.",
            "assistant_text": "I'm sorry, I ran into a problem. Please try again."
        }), 500

# --- Run the Application ---
if __name__ == '__main__':
    app.run(debug=True, port=5001)