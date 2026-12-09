from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.api.utils import book_out, category_map
from app.models import Book, Favorite
from app.schemas import BookOut

router = APIRouter(tags=["收藏"])


@router.get("/favorites", response_model=list[BookOut])
async def list_favorites(user: CurrentUser, db: DbSession):
    ids = (await db.execute(select(Favorite.book_id).where(Favorite.user_id == user.id))).scalars().all()
    if not ids:
        return []
    books = (await db.execute(select(Book).where(Book.id.in_(ids)))).scalars().all()
    cats = await category_map(db)
    return [book_out(b, cats.get(b.category_id, "")) for b in books]


@router.post("/favorites/{book_id}", status_code=201)
async def add_favorite(book_id: int, user: CurrentUser, db: DbSession):
    book = (await db.execute(select(Book).where(Book.id == book_id))).scalar_one_or_none()
    if not book:
        raise HTTPException(404, "图书不存在")
    exist = (await db.execute(select(Favorite).where(Favorite.user_id == user.id, Favorite.book_id == book_id))).first()
    if exist:
        return {"favorited": True, "message": "已在收藏列表"}
    db.add(Favorite(user_id=user.id, book_id=book_id))
    await db.commit()
    return {"favorited": True, "message": "收藏成功"}


@router.delete("/favorites/{book_id}")
async def remove_favorite(book_id: int, user: CurrentUser, db: DbSession):
    fav = (await db.execute(select(Favorite).where(Favorite.user_id == user.id, Favorite.book_id == book_id))).scalar_one_or_none()
    if fav:
        await db.delete(fav)
        await db.commit()
    return {"favorited": False, "message": "已取消收藏"}
