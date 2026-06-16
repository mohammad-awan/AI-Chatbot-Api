import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.rate_limit import enforce_chat_rate_limit
from app.core.security import get_current_user
from app.db.database import SessionLocal, get_db
from app.db.models import Chat, User
from app.schemas.chat import ChatHistoryItem, ChatRequest, ChatResponse
from app.services.ai_service import generate_ai_response, stream_ai_response

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


@router.post("", response_model=ChatResponse)
def create_chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    enforce_chat_rate_limit(current_user.id)

    ai_response = generate_ai_response(payload.message)

    chat = Chat(
        user_id=current_user.id,
        user_message=payload.message,
        ai_response=ai_response,
    )

    db.add(chat)
    db.commit()
    db.refresh(chat)

    return ChatResponse(
        chat_id=chat.id,
        user_message=chat.user_message,
        ai_response=chat.ai_response,
    )


@router.post("/stream")
def stream_chat(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    enforce_chat_rate_limit(current_user.id)

    def event_generator():
        full_response = ""

        try:
            for chunk in stream_ai_response(payload.message):
                full_response += chunk

                yield f"data: {json.dumps({'delta': chunk})}\n\n"

            db = SessionLocal()

            try:
                chat = Chat(
                    user_id=current_user.id,
                    user_message=payload.message,
                    ai_response=full_response,
                )

                db.add(chat)
                db.commit()
                db.refresh(chat)

                yield f"event: done\ndata: {json.dumps({'chat_id': chat.id})}\n\n"

            finally:
                db.close()

        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'error': str(exc)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )


@router.get("/history", response_model=list[ChatHistoryItem])
def get_chat_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    chats = (
        db.query(Chat)
        .filter(Chat.user_id == current_user.id)
        .order_by(Chat.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return chats


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id, Chat.user_id == current_user.id)
        .first()
    )

    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat not found.",
        )

    db.delete(chat)
    db.commit()

    return None