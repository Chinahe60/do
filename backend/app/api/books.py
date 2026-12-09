from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, or_, select

from app.api.deps import DbSession, OptionalUser
from app.api.utils import book_out, category_map
from app.models import Book, Category, Favorite
from app.schemas import BookOut, BookPage, CategoryNode

router = APIRouter(tags=["图书与分类"])


@router.get("/categories", response_model=list[CategoryNode])
async def category_tree(db: DbSession):
    cats = (await db.execute(select(Category).order_by(Category.sort, Category.id))).scalars().all()
    counts = dict(
        (await db.execute(select(Book.category_id, func.count(Book.id)).where(Book.status.is_(True)).group_by(Book.category_id))).all()
    )
    nodes: dict[int, CategoryNode] = {
        c.id: CategoryNode(
            id=c.id, name=c.name, description=c.description, parent_id=c.parent_id, sort=c.sort, book_count=counts.get(c.id, 0)
        )
        for c in cats
    }
    roots: list[CategoryNode] = []
    for node in nodes.values():
        if node.parent_id and node.parent_id in nodes:
            nodes[node.parent_id].children.append(node)
        else:
            roots.append(node)
    for root in roots:
        root.book_count += sum(child.book_count for child in root.children)
    return roots


@router.get("/books", response_model=BookPage)
async def list_books(
    db: DbSession,
    q: str = "",
    category_id: int | None = None,
    sort: str = Query("relevance", pattern="^relevance|publish|stock|hot|rating$"),
    only_available: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
):
    stmt = select(Book).where(Book.status.is_(True))
    if q.strip():
        kw = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Book.title.like(kw), Book.author.like(kw), Book.isbn.like(kw), Book.description.like(kw))
        )
    if category_id:
        sub = select(Category.id).where(Category.parent_id == category_id)
        ids = [category_id] + list((await db.execute(sub)).scalars().all())
        stmt = stmt.where(Book.category_id.in_(ids))
    if only_available:
        stmt = stmt.where(Book.stock > 0)

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()

    order = {
        "relevance": (Book.stock > 0).desc(),
        "publish": Book.publish_date.desc().nullslast(),
        "stock": Book.stock.desc(),
        "hot": Book.borrow_count.desc(),
        "rating": Book.rating.desc(),
    }[sort]
    if q.strip() and sort == "relevance":
        stmt = stmt.order_by((Book.stock > 0).desc(), Book.borrow_count.desc(), Book.id.asc())
    else:
        stmt = stmt.order_by(order, Book.borrow_count.desc(), Book.id.asc())

    offset = (page - 1) * page_size
    rows = (await db.execute(stmt.offset(offset).limit(page_size))).scalars().all()
    cats = await category_map(db)
    return BookPage(total=total, page=page, page_size=page_size, items=[book_out(b, cats.get(b.category_id, "")) for b in rows])


@router.get("/books/{book_id}", response_model=BookOut)
async def book_detail(book_id: int, db: DbSession):
    book = (await db.execute(select(Book).where(Book.id == book_id))).scalar_one_or_none()
    if not book:
        raise HTTPException(404, "图书不存在")
    cats = await category_map(db)
    return book_out(book, cats.get(book.category_id, ""))


@router.get("/books/{book_id}/favorite")
async def favorite_state(book_id: int, db: DbSession, user: OptionalUser):
    if not user:
        return {"favorited": False}
    row = (await db.execute(select(Favorite).where(Favorite.user_id == user.id, Favorite.book_id == book_id))).first()
    return {"favorited": bool(row)}
