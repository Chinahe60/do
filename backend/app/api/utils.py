from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Borrow, Book
from app.schemas import BookOut, BorrowOut


async def refresh_overdue(db: AsyncSession) -> None:
    await db.execute(
        update(Borrow)
        .where(Borrow.status == "borrowed", Borrow.due_date < datetime.now())
        .values(status="overdue")
    )
    await db.commit()


def book_out(book: Book, category_name: str = "") -> BookOut:
    return BookOut(
        id=book.id,
        title=book.title,
        author=book.author,
        isbn=book.isbn,
        category_id=book.category_id,
        category_name=category_name,
        publisher=book.publisher,
        publish_date=book.publish_date,
        stock=book.stock,
        total=book.total,
        cover=book.cover,
        description=book.description,
        borrow_count=book.borrow_count,
        rating=book.rating,
        status=book.status,
        has_ebook=bool(book.ebook_path),
    )


def borrow_out(borrow: Borrow, book: Book | None, category_name: str = "") -> BorrowOut:
    now = datetime.now()
    status = borrow.status
    if status == "borrowed" and borrow.due_date < now:
        status = "overdue"
    overdue_days = max(0, (now - borrow.due_date).days) if status == "overdue" else 0
    remaining = max(0, (borrow.due_date - now).days) if status in ("borrowed", "returning") else 0
    return BorrowOut(
        id=borrow.id,
        user_id=borrow.user_id,
        user_name=borrow.user_name,
        book_id=borrow.book_id,
        book_title=book.title if book else "",
        book_author=book.author if book else "",
        book_cover=book.cover if book else "",
        category_name=category_name,
        borrow_date=borrow.borrow_date,
        due_date=borrow.due_date,
        return_date=borrow.return_date,
        status=status,
        overdue_days=overdue_days,
        remaining_days=remaining,
    )


async def category_map(db: AsyncSession) -> dict[int, str]:
    from app.models import Category

    rows = (await db.execute(select(Category.id, Category.name))).all()
    return {r[0]: r[1] for r in rows}
