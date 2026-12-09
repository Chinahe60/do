from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.deps import DbSession, OptionalUser
from app.api.utils import book_out, category_map
from app.models import Book
from app.schemas import BookOut
from app.services import recommend_service

router = APIRouter(tags=["推荐"])


def _payload(items: list[dict], cats: dict[int, str]) -> list[dict]:
    return [
        {"book": book_out(item["book"], cats.get(item["book"].category_id, "")), "reason": item["reason"], "score": item["score"], "mode": item["mode"]}
        for item in items
    ]


@router.get("/recommend/home")
async def home_recommend(db: DbSession, user: OptionalUser, limit: int = Query(10, ge=1, le=20)):
    cats = await category_map(db)
    if user:
        items = await recommend_service.recommend_for_user(db, user.id, limit)
        if items:
            return _payload(items, cats)
    books = (
        await db.execute(select(Book).where(Book.status.is_(True), Book.stock > 0).order_by(Book.borrow_count.desc(), Book.rating.desc()).limit(limit))
    ).scalars().all()
    return _payload([{"book": b, "reason": "全馆热门借阅榜", "score": 0.0, "mode": "hot"} for b in books], cats)


@router.get("/recommend/similar/{book_id}")
async def similar(book_id: int, db: DbSession, limit: int = Query(6, ge=1, le=12)):
    cats = await category_map(db)
    items = await recommend_service.similar_books(db, book_id, limit)
    if not items:
        book = (await db.execute(select(Book).where(Book.id == book_id))).scalar_one_or_none()
        pool = (
            await db.execute(
                select(Book).where(Book.status.is_(True), Book.id != book_id, Book.category_id == (book.category_id if book else None)).limit(limit)
            )
        ).scalars().all()
        items = [{"book": b, "reason": "同分类馆藏", "score": 0.0, "mode": "category"} for b in pool]
    return _payload(items, cats)
