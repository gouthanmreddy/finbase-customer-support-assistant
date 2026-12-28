import logging

from fastapi import APIRouter, HTTPException
from google.genai import errors

from app.schemas.chat_schema import ChatRequest, ChatResponse
from app.services.llm_service import answer

router = APIRouter(prefix="/api")


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    try:
        return answer(request.question, request.history)
    except errors.APIError as error:
        logging.exception("Gemini request failed")
        busy = error.code == 429
        raise HTTPException(429 if busy else 502,
                            "The assistant is busy. Try again in a minute." if busy
                            else "The language model request failed.")