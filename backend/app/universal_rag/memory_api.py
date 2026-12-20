from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict

from .memory import (
    create_conversation,
    list_conversations,
    get_conversation,
    get_messages,
    save_exchange,
    delete_conversation,
)

router = APIRouter(prefix="/api/rag/conversations")


class ConversationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(
        default="New conversation",
        min_length=1,
        max_length=120,
    )


@router.get("")
def conversations():
    return {"conversations": list_conversations()}


@router.post("")
def create(request: ConversationCreate):
    return create_conversation(request.title)


@router.get("/{identifier}")
def history(identifier: str):
    conversation = get_conversation(identifier)

    if not conversation:
        raise HTTPException(404, "Conversation not found")

    return {
        "conversation": conversation,
        "messages": get_messages(identifier),
    }


@router.delete("/{identifier}")
def remove(identifier: str):
    if not delete_conversation(identifier):
        raise HTTPException(404, "Conversation not found")

    return {"status": "deleted"}
