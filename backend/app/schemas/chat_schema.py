from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    history: list[str] = Field(default_factory=list, description="Earlier questions, oldest first")


class Source(BaseModel):
    source: str
    file: str
    page: int
    text: str


class ChatResponse(BaseModel):
    answer: str
    found: bool
    sources: list[Source]
    search_query: str