import re
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.config import BASE_DIR
from app.models import Book, ReadingRecord
from app.schemas import EbookOut, ReadProgressIn, ReadProgressOut

router = APIRouter(tags=["电子阅读"])

PAGE_MARK = "[[PAGE]]"


def _load_pages(book: Book) -> list[str]:
    path = Path(book.ebook_path)
    if not path.is_absolute():
        path = BASE_DIR / book.ebook_path
    if not path.exists():
        raise HTTPException(404, "电子书文件缺失，请联系管理员")
    text = path.read_text(encoding="utf-8")
    if PAGE_MARK in text:
        pages = [p.strip() for p in text.split(PAGE_MARK)]
    else:
        chunks = re.split(r"\n{2,}", text)
        pages, buf = [], ""
        for chunk in chunks:
            if len(buf) + len(chunk) > 700 and buf:
                pages.append(buf.strip())
                buf = chunk
            else:
                buf += ("\n\n" if buf else "") + chunk
        if buf.strip():
            pages.append(buf.strip())
    return [p for p in pages if p]


@router.get("/books/{book_id}/ebook", response_model=EbookOut)
async def get_ebook(book_id: int, user: CurrentUser, db: DbSession):
    book = (await db.execute(select(Book).where(Book.id == book_id))).scalar_one_or_none()
    if not book:
        raise HTTPException(404, "图书不存在")
    if not book.ebook_path:
        raise HTTPException(404, "该图书暂无电子版")
    pages = _load_pages(book)
    return EbookOut(book_id=book.id, title=book.title, pages=pages, total_pages=len(pages))


@router.get("/reading/{book_id}", response_model=ReadProgressOut)
async def get_progress(book_id: int, user: CurrentUser, db: DbSession):
    row = (
        await db.execute(select(ReadingRecord).where(ReadingRecord.user_id == user.id, ReadingRecord.book_id == book_id))
    ).scalar_one_or_none()
    if not row:
        return ReadProgressOut(book_id=book_id, last_page=0, total_pages=0, read_seconds=0, update_time=None)
    return ReadProgressOut.model_validate(row)


@router.put("/reading/{book_id}", response_model=ReadProgressOut)
async def save_progress(book_id: int, data: ReadProgressIn, user: CurrentUser, db: DbSession):
    row = (
        await db.execute(select(ReadingRecord).where(ReadingRecord.user_id == user.id, ReadingRecord.book_id == book_id))
    ).scalar_one_or_none()
    if row:
        row.last_page = data.last_page
        row.total_pages = data.total_pages or row.total_pages
        row.read_seconds += max(0, data.seconds)
        row.update_time = datetime.now()
    else:
        row = ReadingRecord(
            user_id=user.id,
            book_id=book_id,
            last_page=data.last_page,
            total_pages=data.total_pages,
            read_seconds=max(0, data.seconds),
        )
        db.add(row)
    await db.commit()
    await db.refresh(row)
    return ReadProgressOut.model_validate(row)
