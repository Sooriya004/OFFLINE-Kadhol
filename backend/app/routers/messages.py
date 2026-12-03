from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.security import decode_access_token
from app.database.connection import SessionLocal, get_db
from app.database.models import Message, User
from app.schemas.connect import MessageCreateRequest, MessageOut
from app.services.conversation_service import get_authorized_conversation
from app.services.matching_service import get_blocked_user_ids
from app.services.realtime_service import ws_manager

router = APIRouter(tags=["Messages & Realtime"])


def _to_message_out(m: Message) -> MessageOut:
    return MessageOut(
        id=m.id,
        conversation_id=m.conversation_id,
        sender_id=m.sender_id,
        content=m.content,
        message_type=m.message_type,
        created_at=m.created_at,
        read_at=m.read_at,
    )


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageOut])
async def list_messages(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_authorized_conversation(db, conversation_id, current_user.id)

    messages = db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    ).scalars().all()

    now = datetime.now(timezone.utc)
    marked_read = False
    for msg in messages:
        if msg.sender_id != current_user.id and msg.read_at is None:
            msg.read_at = now
            marked_read = True

    if marked_read:
        db.commit()
        await ws_manager.broadcast(
            conversation_id,
            {"type": "messages_read", "reader_id": current_user.id, "read_at": now.isoformat()},
        )

    return [_to_message_out(m) for m in messages]


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    conversation_id: str,
    payload: MessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv, _, other_user_id = get_authorized_conversation(db, conversation_id, current_user.id)

    if other_user_id in get_blocked_user_ids(db, current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot message a blocked user.")
    if conv.status == "paused":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This conversation is paused. Resume it before sending new messages.",
        )
    if conv.status == "closed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This conversation has been closed.",
        )

    msg = Message(
        conversation_id=conv.id,
        sender_id=current_user.id,
        content=payload.content,
        message_type="text",
    )
    conv.updated_at = datetime.now(timezone.utc)
    db.add(msg)
    db.commit()
    db.refresh(msg)

    out = _to_message_out(msg)
    await ws_manager.broadcast(conversation_id, {"type": "new_message", "message": out.model_dump(mode="json")})
    return out


@router.websocket("/ws/conversations/{conversation_id}")
async def conversation_websocket(
    websocket: WebSocket,
    conversation_id: str,
    token: str = Query(default=""),
):
    if not token:
        await websocket.close(code=4401)
        return

    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4401)
            return
    except jwt.PyJWTError:
        await websocket.close(code=4401)
        return

    db = SessionLocal()
    try:
        get_authorized_conversation(db, conversation_id, user_id)
    except HTTPException:
        await websocket.close(code=4403)
        return
    finally:
        db.close()

    await ws_manager.connect(conversation_id, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text('{"type":"pong"}')
    except WebSocketDisconnect:
        ws_manager.disconnect(conversation_id, websocket)
    except Exception:
        ws_manager.disconnect(conversation_id, websocket)
