# Flask Voice Assistant

A web-based voice assistant that leverages the power of Google's Gemini, Speech-to-Text, and Text-to-Speech APIs, served by a lightweight Flask backend. It captures audio in the browser, transcribes it, gets an intelligent response from Gemini, and speaks the answer back to the user.

### Core Technologies
*   **Backend**: Python, Flask
*   **Frontend**: HTML5, CSS3, JavaScript (Web Audio API)
*   **AI Services (Google Cloud)**: Vertex AI (Gemini), Speech-to-Text, Text-to-Speech

### Project Structure
```
flask-voice-assistant/
├── static/                 # Contains static assets for the web frontend.
│   ├── css/
│   │   └── styles.css      # Defines the visual appearance of the chat interface.
│   └── js/
│       └── script.js       # Handles microphone recording and communication with the backend.
├── templates/
│   └── index.html          # The main HTML page for the chat application.
├── .env                    # (User-created) Stores secret environment variables.
├── .env.example            # Template showing which environment variables are needed.
├── .gitignore              # Specifies files for Git to ignore (like .env and venv).
├── README.md               # This file: Project documentation and setup instructions.
├── requirements.txt        # Lists all required Python packages for the project.
└── run.py                  # The main Flask application; runs the server and handles all logic.
```

### System Architecture
1.  **User Input**: The browser's `MediaRecorder` API captures user speech.
2.  **Backend Request**: The audio is sent to the Flask `/chat` endpoint.
3.  **Speech-to-Text**: The audio is transcribed to text using the Google Cloud Speech-to-Text API.
4.  **AI Processing**: The text is sent to the Gemini model via the Vertex AI API to generate a response.
5.  **Text-to-Speech**: The model's response is converted back into audio using the Google Cloud Text-to-Speech API.
6.  **Playback**: The server sends the response text and audio back to the browser for display and playback.

---

## Setup and Installation

#### 1. Prerequisites
*   Python 3.8+
*   Google Cloud SDK (`gcloud` CLI)
*   A Google Cloud Project with billing enabled.

#### 2. Clone & Prepare Environment
```bash
# Clone the repository
git clone https://gitlab.com/shraddhashaha/adk-flask-voice-assistant.git
cd adk-flask-voice-assistant

# Create and activate a virtual environment
python -m venv venv
# On Windows: venv\Scripts\activate
# On macOS/Linux: source venv/bin/activate
```

#### 3. Install Dependencies
Install all required packages from the `requirements.txt` file.
```bash
pip install -r requirements.txt
```

#### 4. Configure Google Cloud

**A. Authenticate the gcloud CLI:**
This command opens a browser for you to log in with your Google account.
```bash
gcloud auth application-default login
```

**B. Set Your Project Configuration:**
Replace `your-gcp-project-id` with your actual Google Cloud Project ID.
```bash
gcloud config set project your-gcp-project-id
```

**C. Enable Necessary APIs:**
In the Google Cloud Console, enable the following APIs for your project:
1.  Vertex AI API
2.  Cloud Speech-to-Text API 
3.  Cloud Text-to-Speech API 

#### 5. Set Environment Variables
Create a `.env` file by making a copy of the example file.

**On macOS/Linux:**
```bash
cp .env.example .env
```
**On Windows:**
```bash
copy .env.example .env
```
Next, open the new `.env` file and replace the placeholder values (like `your_project_id_here`) with your actual configuration.

---

## Running the Application

With your virtual environment activated, start the Flask development server.
```bash
python run.py
```
Open your web browser and navigate to `http://127.0.0.1:5001`. Grant microphone access when prompted and start chatting!

## Troubleshooting
*   **Permission Denied / 403 Error**: Ensure the APIs from Step 4C are enabled and that you authenticated with the correct Google account.
*   **Microphone Not Working**: Check for a microphone icon in your browser's address bar and grant permission to the site.

## Future Improvements
*   Implement a "Stop" button to interrupt the assistant.
*   Add a voice visualizer while the user is speaking.
*   Allow users to choose different assistant voices.
*   Dockerize the application for easier deployment.