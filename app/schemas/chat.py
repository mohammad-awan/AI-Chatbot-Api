from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class ChatResponse(BaseModel):
    chat_id: int
    user_message: str
    ai_response: str


class ChatHistoryItem(BaseModel):
    id: int
    user_message: str
    ai_response: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)