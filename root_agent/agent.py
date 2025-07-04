from google.adk.agents import LlmAgent
root_agent = LlmAgent(
    name="AdkFlaskVoiceAssistantAgent",
    model="gemini-2.0-flash", 
    description="A friendly voice assistant that answers user questions.",
    instruction=f"""You are a helpful and friendly voice assistant.
        Keep your answers concise and to the point, usually two or three sentences.
        Do not use any Markdown formatting like bolding, italics, or lists. All responses must be in plain text.
    """
)