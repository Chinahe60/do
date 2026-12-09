from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.api.utils import borrow_out, category_map, refresh_overdue
from app.models import Book, Borrow
from app.schemas import BorrowIn, BorrowOut
from app.services.borrow_service import create_borrow, request_return

router = APIRouter(tags=["借阅"])

ACTIVE = ("pending", "borrowed", "overdue", "returning")


@router.post("/borrows", response_model=BorrowOut)
async def borrow_book(data: BorrowIn, user: CurrentUser, db: DbSession):
    book = (await db.execute(select(Book).where(Book.id == data.book_id))).scalar_one_or_none()
    if not book:
        from fastapi import HTTPException

        raise HTTPException(404, "图书不存在")
    borrow = await create_borrow(db, user, book)
    cats = await category_map(db)
    return borrow_out(borrow, book, cats.get(book.category_id, ""))


@router.get("/borrows/my", response_model=list[BorrowOut])
async def my_borrows(
    user: CurrentUser,
    db: DbSession,
    scope: str = Query("active", pattern="^active|history|all$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
):
    await refresh_overdue(db)
    stmt = select(Borrow).where(Borrow.user_id == user.id)
    if scope == "active":
        stmt = stmt.where(Borrow.status.in_(ACTIVE))
    elif scope == "history":
        stmt = stmt.where(Borrow.status.in_(["returned", "rejected"]))
    stmt = stmt.order_by(Borrow.borrow_date.desc()).offset((page - 1) * page_size).limit(page_size)
    rows = (await db.execute(stmt)).scalars().all()

    books = {b.id: b for b in (await db.execute(select(Book).where(Book.id.in_([r.book_id for r in rows])))).scalars().all()} if rows else {}
    cats = await category_map(db)
    return [borrow_out(r, books.get(r.book_id), cats.get(books[r.book_id].category_id, "") if r.book_id in books else "") for r in rows]


@router.post("/borrows/{borrow_id}/return", response_model=BorrowOut)
async def return_book(borrow_id: int, user: CurrentUser, db: DbSession):
    from fastapi import HTTPException

    borrow = (await db.execute(select(Borrow).where(Borrow.id == borrow_id, Borrow.user_id == user.id))).scalar_one_or_none()
    if not borrow:
        raise HTTPException(404, "借阅记录不存在")
    book = (await db.execute(select(Book).where(Book.id == borrow.book_id))).scalar_one()
    borrow = await request_return(db, borrow, book)
    cats = await category_map(db)
    return borrow_out(borrow, book, cats.get(book.category_id, ""))
