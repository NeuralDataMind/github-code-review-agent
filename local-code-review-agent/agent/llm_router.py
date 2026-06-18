from typing import Any

from dotenv import load_dotenv
from google.genai.errors import ServerError
from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

from config import CHAT_MODEL, GROQ_CHAT_MODEL


load_dotenv()


def normalize_llm_content(content: Any) -> str:
    """
    Converts LangChain/Gemini/Groq response content into plain text.
    """
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []

        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
            else:
                parts.append(str(item))

        return "\n".join(parts)

    return str(content)


def get_gemini_model():
    return ChatGoogleGenerativeAI(
        model=CHAT_MODEL,
        temperature=0,
    )


def get_groq_model():
    return ChatGroq(
        model=GROQ_CHAT_MODEL,
        temperature=0,
    )


def invoke_with_fallback(prompt: BaseMessage) -> str:
    """
    Calls Gemini first.
    If Gemini fails, falls back to Groq.

    Returns plain response text.
    """

    # 1. Try Gemini first
    try:
        gemini = get_gemini_model()
        response = gemini.invoke(prompt)
        return normalize_llm_content(response.content)

    except ServerError as e:
        print(f"[LLM Router] Gemini unavailable. Falling back to Groq. Error: {e}")

    except Exception as e:
        print(f"[LLM Router] Gemini failed. Falling back to Groq. Error: {e}")

    # 2. Fallback to Groq
    try:
        groq = get_groq_model()
        response = groq.invoke(prompt)
        return normalize_llm_content(response.content)

    except Exception as e:
        raise RuntimeError(f"Both Gemini and Groq failed. Groq error: {e}")