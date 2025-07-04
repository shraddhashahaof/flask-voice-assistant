import os
import base64
import uuid
import asyncio

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

# --- Core ADK Imports ---
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

# --- Google Cloud Client Imports ---
from google.cloud import speech
from google.cloud import texttospeech

try:
    from root_agent.agent import root_agent
    print("✅ ADK root_agent loaded successfully.")
except ImportError:
    print("❌ Error: Could not import root_agent from agent.py.")
    root_agent = None

# --- Initial Setup and Configuration ---
load_dotenv()
app = Flask(__name__)

# --- ADK Setup ---
APP_NAME = "FlaskVoiceAssistant"
USER_ID = "web_user"
session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service) if root_agent else None

# In-memory set to track which sessions have been created in the ADK service
session_initialized = set()

# --- Google Cloud Client Initialization ---
try:
    speech_client = speech.SpeechClient()
    tts_client = texttospeech.TextToSpeechClient()
    print("✅ Google Cloud Speech and TTS clients initialized successfully.")
except Exception as e:
    print(f"❌ Error initializing Google Cloud clients: {e}")
    print("👉 Please ensure you have run 'gcloud auth application-default login'.")
    speech_client = None
    tts_client = None

def is_server_ready():
    """Checks if all necessary components are initialized."""
    return runner and speech_client and tts_client

# --- Flask Routes ---
@app.route('/')
def index():
    """Renders the main chat page."""
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """
    Handles the voice interaction by orchestrating STT, ADK Agent, and TTS.
    """
    if not is_server_ready():
        return jsonify({
            "error": "Server-side configuration issue.",
            "assistant_text": "I'm sorry, the server is not configured correctly. Please check the server logs."
        }), 500

    try:
        session_id = request.form.get('session_id')
        if not session_id:
            session_id = str(uuid.uuid4())

        # Create a new session in the ADK service if it's the first message.
        if session_id not in session_initialized:
            asyncio.run(session_service.create_session(
                app_name=APP_NAME, user_id=USER_ID, session_id=session_id
            ))
            session_initialized.add(session_id)
            print(f"✅ Created new ADK session: {session_id}")

        audio_file = request.files['audio_data']
        audio_content = audio_file.read()

        # Part 1: Speech-to-Text (STT)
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

        # Part 2: Get Agent Response via ADK Runner
        adk_message = genai_types.Content(role="user", parts=[genai_types.Part(text=user_text)])
        
        async def get_agent_response():
            final_text = "Sorry, I had an issue processing that." 
            async for event in runner.run_async(
                user_id=USER_ID, session_id=session_id, new_message=adk_message
            ):
                if event.is_final_response() and event.content:
                    final_text = event.content.parts[0].text
                    break 
            return final_text

        assistant_text = asyncio.run(get_agent_response())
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