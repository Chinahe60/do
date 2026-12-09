from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Borrow, Book, User

ACTIVE_STATUS = ("pending", "borrowed", "overdue", "returning")


async def _active_count(db: AsyncSession, user_id: int) -> int:
    stmt = select(func.count(Borrow.id)).where(Borrow.user_id == user_id, Borrow.status.in_(ACTIVE_STATUS))
    return (await db.execute(stmt)).scalar_one()


async def create_borrow(db: AsyncSession, user: User, book: Book) -> Borrow:
    if not book.status:
        raise HTTPException(400, "该图书已下架，暂不可借阅")
    if book.stock <= 0:
        raise HTTPException(400, "该图书暂无可借库存")
    duplicate = (
        await db.execute(
            select(Borrow).where(Borrow.user_id == user.id, Borrow.book_id == book.id, Borrow.status.in_(ACTIVE_STATUS))
        )
    ).first()
    if duplicate:
        raise HTTPException(400, "该书已在你的借阅流程中，请勿重复借阅")
    if await _active_count(db, user.id) >= settings.max_borrow:
        raise HTTPException(400, f"已达到可借上限（{settings.max_borrow} 本），请先归还")

    now = datetime.now()
    borrow = Borrow(
        user_id=user.id,
        book_id=book.id,
        user_name=user.real_name or user.username,
        borrow_date=now,
        due_date=now + timedelta(days=settings.borrow_days),
        status="borrowed" if settings.auto_approve_borrow else "pending",
        remark="读者自助借阅" if settings.auto_approve_borrow else "待管理员确认",
    )
    db.add(borrow)
    if settings.auto_approve_borrow:
        book.stock -= 1
        book.borrow_count += 1
    await db.commit()
    await db.refresh(borrow)
    return borrow


async def approve_borrow(db: AsyncSession, borrow: Borrow, book: Book) -> Borrow:
    if borrow.status != "pending":
        raise HTTPException(400, "该申请不处于待确认状态")
    if not book.status or book.stock <= 0:
        borrow.status = "rejected"
        borrow.remark = "库存不足，管理员驳回"
        await db.commit()
        raise HTTPException(400, "库存不足，已自动驳回该申请")
    borrow.status = "borrowed"
    borrow.remark = "管理员确认借出"
    borrow.borrow_date = datetime.now()
    borrow.due_date = datetime.now() + timedelta(days=settings.borrow_days)
    book.stock -= 1
    book.borrow_count += 1
    await db.commit()
    await db.refresh(borrow)
    return borrow


async def reject_borrow(db: AsyncSession, borrow: Borrow, reason: str = "") -> Borrow:
    if borrow.status not in ("pending", "returning"):
        raise HTTPException(400, "该记录不处于待处理状态")
    borrow.status = "rejected" if borrow.status == "pending" else "borrowed"
    borrow.remark = reason or "管理员驳回"
    await db.commit()
    await db.refresh(borrow)
    return borrow


async def request_return(db: AsyncSession, borrow: Borrow, book: Book) -> Borrow:
    if borrow.status not in ("borrowed", "overdue"):
        raise HTTPException(400, "该借阅记录不可归还")
    now = datetime.now()
    if settings.auto_approve_borrow:
        borrow.status = "returned"
        borrow.return_date = now
        borrow.remark = "读者自助归还"
        book.stock = min(book.total, book.stock + 1)
    else:
        borrow.status = "returning"
        borrow.remark = "待管理员确认归还"
    await db.commit()
    await db.refresh(borrow)
    return borrow


async def confirm_return(db: AsyncSession, borrow: Borrow, book: Book) -> Borrow:
    if borrow.status not in ("returning", "borrowed", "overdue"):
        raise HTTPException(400, "该借阅记录不处于可归还状态")
    borrow.status = "returned"
    borrow.return_date = datetime.now()
    borrow.remark = "管理员确认归还"
    book.stock = min(book.total, book.stock + 1)
    await db.commit()
    await db.refresh(borrow)
    return borrow
