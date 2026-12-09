from fastapi import APIRouter
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, OptionalUser
from app.api.utils import book_out, category_map
from app.models import ChatLog, SearchLog
from app.schemas import AiSearchIn, AiSearchItem, AiSearchOut, ChatIn, ChatOut
from app.services import ai_service

router = APIRouter(prefix="/ai", tags=["AI 能力"])


@router.post("/search", response_model=AiSearchOut)
async def semantic_search(data: AiSearchIn, db: DbSession, user: OptionalUser):
    if not data.query.strip():
        return AiSearchOut(query=data.query, mode="local", intent={}, items=[], elapsed_ms=0, message="请输入检索内容")
    result = await ai_service.semantic_search(db, data.query.strip(), data.limit)
    cats = result.pop("cat_map", {})
    items = [
        AiSearchItem(book=book_out(item["book"], cats.get(item["book"].category_id, "")), score=item["score"], reason=item["reason"])
        for item in result["items"]
    ]
    db.add(
        SearchLog(
            user_id=user.id if user else None,
            query=data.query.strip()[:200],
            mode=result["mode"],
            result_count=len(items),
        )
    )
    await db.commit()
    return AiSearchOut(
        query=result["query"],
        mode=result["mode"],
        intent=result["intent"],
        items=items,
        elapsed_ms=result["elapsed_ms"],
        fallback=result["fallback"],
        message=result["message"],
    )


@router.post("/assistant", response_model=ChatOut)
async def assistant(data: ChatIn, user: CurrentUser, db: DbSession):
    result = await ai_service.assistant_answer(db, user, data.message.strip(), data.history)
    db.add(ChatLog(user_id=user.id, question=data.message.strip()[:500], answer=result["answer"]))
    await db.commit()
    return ChatOut(answer=result["answer"], mode=result["mode"], references=result["references"])


@router.get("/status")
async def ai_status(db: DbSession):
    from app.core.config import settings

    logs = (await db.execute(select(func.count(SearchLog.id)))).scalar_one()
    chats = (await db.execute(select(func.count(ChatLog.id)))).scalar_one()
    return {
        "llm_configured": settings.llm_ready,
        "model": settings.llm_model if settings.llm_ready else "",
        "fallback": "关键词 + 本地语义匹配" if not settings.llm_ready else "大模型不可用时自动降级",
        "search_total": logs,
        "chat_total": chats,
    }
