import os
from typing import List, Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

try:
    from google import genai  # type: ignore[import]
except ImportError:  # pragma: no cover - handled at runtime in configure_gemini
    genai = None  # type: ignore[assignment]


# Prefer GEMINI_API_KEY but also fall back to GOOGLE_API_KEY for convenience.
PRIMARY_API_KEY_ENV = "GEMINI_API_KEY"
FALLBACK_API_KEY_ENV = "GOOGLE_API_KEY"


class Message(BaseModel):
    role: Literal["user", "assistant", "system"] = Field(
        ..., description="Role of the message author"
    )
    content: str = Field(..., description="Plain text content of the message")


class ChatRequest(BaseModel):
    messages: List[Message] = Field(
        ..., description="Conversation history, newest message last"
    )
    model: str = Field(
        default="gemini-2.5-flash-lite", description="Gemini model name to use"
    )
    temperature: float = Field(
        default=0.4, ge=0.0, le=2.0, description="Sampling temperature"
    )


class ChatResponse(BaseModel):
    reply: str


class SummarizeRequest(BaseModel):
    prompt: str = Field(..., description="Topic or query the user wants to research")


class SummarizeResponse(BaseModel):
    summary: str


def configure_gemini():
    """
    Return an initialized Gemini client using the google.genai SDK.
    """
    if genai is None:
        raise RuntimeError(
            "The 'google-generativeai' package is not installed or could not be imported. "
            "Install it with: pip install google-generativeai"
        )

    api_key = os.getenv(PRIMARY_API_KEY_ENV) or os.getenv(FALLBACK_API_KEY_ENV)
    if not api_key:
        raise RuntimeError(
            f"Neither {PRIMARY_API_KEY_ENV} nor {FALLBACK_API_KEY_ENV} environment variables are set. "
            "Create a Google API key for Gemini and export one of them before starting the server."
        )

    return genai.Client(api_key=api_key)


app = FastAPI(
    title="AI Agents App (Gemini)",
    description="Simple backend for AI agents powered by Google Gemini.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse("app/static/index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """
    Basic chat-style agent endpoint using Gemini (similar to the Kaggle root_agent).
    """
    try:
        client = configure_gemini()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    # Mimic the Kaggle 'helpful_assistant' agent instruction.
    system_instruction = (
        "You are a helpful assistant. Use web search tools for current information or "
        "when you are unsure."
    )

    conversation_texts = [f"system: {system_instruction}"]
    for msg in request.messages:
        conversation_texts.append(f"{msg.role}: {msg.content}")

    prompt = "\n".join(conversation_texts)

    try:
        response = client.models.generate_content(
            model=request.model or "gemini-2.5-flash-lite",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                temperature=request.temperature,
            ),
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Gemini error: {exc}") from exc

    reply_text: Optional[str] = getattr(response, "text", None)
    if not reply_text:
        raise HTTPException(status_code=500, detail="Empty response from Gemini")

    return ChatResponse(reply=reply_text)


@app.post("/api/summarize", response_model=SummarizeResponse)
def summarize(request: SummarizeRequest) -> SummarizeResponse:
    """
    Research the user's prompt on the web and return ~150 words about it,
    using a Gemini model with web-search tools (similar spirit to the Kaggle agent).
    """
    try:
        client = configure_gemini()
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    system_instruction = (
        "You are a web research agent. Use online information via the google_search tool "
        "to research the user's topic. Then write a concise, factual summary of "
        "EXACTLY 150 words (no more, no less). After the summary, on a new line, write "
        "'Sources:' followed by 2–4 of the most relevant URLs you used, comma-separated. "
        "Do not include any extra commentary or disclaimers; just follow this format."
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=[
                system_instruction,
                f"Topic: {request.prompt}",
            ],
            config=genai.types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=512,
                tools=[genai.types.Tool(google_search=genai.types.GoogleSearch())],
            ),
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Gemini error: {exc}") from exc

    summary_text: Optional[str] = getattr(response, "text", None)
    if summary_text:
        summary_text = summary_text.strip()

    if not summary_text:
        raise HTTPException(status_code=500, detail="Empty response from Gemini")

    # Enforce the 150-word main summary, preserving any 'Sources:' line.
    if "Sources:" in summary_text:
        main_part, sources_part = summary_text.rsplit("Sources:", 1)
        words = main_part.split()
        if len(words) > 150:
            main_part = " ".join(words[:150])
        summary_text = main_part.strip() + "\nSources:" + sources_part
    else:
        words = summary_text.split()
        if len(words) > 150:
            summary_text = " ".join(words[:150])

    return SummarizeResponse(summary=summary_text)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
