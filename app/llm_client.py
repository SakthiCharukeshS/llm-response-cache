import google.generativeai as genai

from app.config import GEMINI_API_KEY, LLM_MODEL

genai.configure(api_key=GEMINI_API_KEY)
_model = genai.GenerativeModel(LLM_MODEL)


def call_llm(prompt: str) -> str:
    response = _model.generate_content(prompt)
    return response.text