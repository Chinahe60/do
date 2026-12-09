from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Book, Borrow, Category, Favorite, ReadingRecord, User
from app.schemas import NameValue, StatsOverview, TopBook, TrendPoint


async def overview(db: AsyncSession) -> StatsOverview:
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = today.replace(day=1)
    book_titles = (await db.execute(select(func.count(Book.id)).where(Book.status.is_(True)))).scalar_one()
    copies = (await db.execute(select(func.coalesce(func.sum(Book.total), 0)).where(Book.status.is_(True)))).scalar_one()
    return StatsOverview(
        book_total=int(copies),
        book_titles=int(book_titles),
        category_total=(await db.execute(select(func.count(Category.id)))).scalar_one(),
        user_total=(await db.execute(select(func.count(User.id)).where(User.role == "user"))).scalar_one(),
        borrow_active=(await db.execute(select(func.count(Borrow.id)).where(Borrow.status.in_(["borrowed", "overdue"])))).scalar_one(),
        borrow_today=(await db.execute(select(func.count(Borrow.id)).where(Borrow.borrow_date >= today))).scalar_one(),
        borrow_month=(await db.execute(select(func.count(Borrow.id)).where(Borrow.borrow_date >= month_start))).scalar_one(),
        overdue_count=(await db.execute(select(func.count(Borrow.id)).where(Borrow.status == "overdue"))).scalar_one(),
        ebook_total=(await db.execute(select(func.count(Book.id)).where(Book.ebook_path != ""))).scalar_one(),
        favorite_total=(await db.execute(select(func.count(Favorite.id)))).scalar_one(),
    )


async def category_distribution(db: AsyncSession) -> list[NameValue]:
    cats = (await db.execute(select(Category.id, Category.name, Category.parent_id))).all()
    counts = dict(
        (await db.execute(select(Book.category_id, func.count(Book.id)).where(Book.status.is_(True)).group_by(Book.category_id))).all()
    )
    name_by_id = {c[0]: c[1] for c in cats}
    root_by_id = {c[0]: (c[2] or c[0]) for c in cats}
    agg: dict[str, int] = {}
    for cid, cnt in counts.items():
        root = root_by_id.get(cid, cid)
        agg[name_by_id.get(root, "未分类")] = agg.get(name_by_id.get(root, "未分类"), 0) + int(cnt)
    ordered = sorted(agg.items(), key=lambda x: x[1], reverse=True)
    return [NameValue(name=k, value=v) for k, v in ordered]


async def borrow_trend(db: AsyncSession, days: int = 7) -> list[TrendPoint]:
    start = (datetime.now() - timedelta(days=days - 1)).replace(hour=0, minute=0, second=0, microsecond=0)
    rows = (
        await db.execute(
            select(func.date(Borrow.borrow_date), func.count(Borrow.id))
            .where(Borrow.borrow_date >= start)
            .group_by(func.date(Borrow.borrow_date))
        )
    ).all()
    data = {str(r[0]): int(r[1]) for r in rows}
    out = []
    for i in range(days):
        d = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        out.append(TrendPoint(date=d[5:], count=data.get(d, 0)))
    return out


async def top_books(db: AsyncSession, limit: int = 8) -> list[TopBook]:
    rows = (
        await db.execute(
            select(Book.id, Book.title, Book.author, func.count(Borrow.id).label("c"))
            .join(Borrow, Borrow.book_id == Book.id)
            .group_by(Book.id)
            .order_by(func.count(Borrow.id).desc())
            .limit(limit)
        )
    ).all()
    return [TopBook(id=r[0], title=r[1], author=r[2], count=int(r[3])) for r in rows]


async def reading_stats(db: AsyncSession) -> dict:
    seconds = (await db.execute(select(func.coalesce(func.sum(ReadingRecord.read_seconds), 0)))).scalar_one()
    readers = (await db.execute(select(func.count(func.distinct(ReadingRecord.user_id))))).scalar_one()
    return {"read_minutes": int(seconds // 60), "readers": int(readers)}
