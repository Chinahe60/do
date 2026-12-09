import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from sqlalchemy import func, or_, select

from app.api.deps import AdminUser, DbSession
from app.api.utils import book_out, borrow_out, category_map, refresh_overdue
from app.core.config import DATA_DIR
from app.models import Book, Borrow, Category, OperationLog, SearchLog, User
from app.schemas import (
    BookIn,
    BookOut,
    BookPage,
    BorrowOut,
    CategoryIn,
    CategoryNode,
    NameValue,
    OperationLogOut,
    StatsOverview,
    TopBook,
    TrendPoint,
    UserAdminOut,
)
from app.services import stats_service
from app.services.borrow_service import approve_borrow, confirm_return, create_borrow, reject_borrow

router = APIRouter(prefix="/admin", tags=["管理端"])


async def _log(db: DbSession, operator: User, action: str, target: str = "", detail: str = "") -> None:
    db.add(OperationLog(operator=operator.username, action=action, target=target, detail=detail))
    await db.commit()


@router.get("/books", response_model=BookPage)
async def admin_books(
    db: DbSession,
    admin: AdminUser,
    q: str = "",
    category_id: int | None = None,
    status: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    stmt = select(Book)
    if q.strip():
        kw = f"%{q.strip()}%"
        stmt = stmt.where(or_(Book.title.like(kw), Book.author.like(kw), Book.isbn.like(kw)))
    if category_id:
        stmt = stmt.where(Book.category_id == category_id)
    if status is not None:
        stmt = stmt.where(Book.status == status)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    rows = (
        await db.execute(stmt.order_by(Book.id.desc()).offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    cats = await category_map(db)
    return BookPage(total=total, page=page, page_size=page_size, items=[book_out(b, cats.get(b.category_id, "")) for b in rows])


@router.post("/books", response_model=BookOut, status_code=201)
async def create_book(data: BookIn, admin: AdminUser, db: DbSession):
    if data.isbn:
        exist = (await db.execute(select(Book).where(Book.isbn == data.isbn))).first()
        if exist:
            raise HTTPException(400, "ISBN 已存在")
    total = data.total if data.total is not None else max(data.stock, 1)
    if data.stock > total:
        raise HTTPException(400, "可借数量不能大于馆藏总量")
    book = Book(
        title=data.title,
        author=data.author,
        isbn=data.isbn or f"AUTO-{uuid.uuid4().hex[:10].upper()}",
        category_id=data.category_id,
        publisher=data.publisher,
        publish_date=data.publish_date,
        stock=data.stock,
        total=total,
        cover=data.cover,
        description=data.description,
        ebook_path=data.ebook_path,
        status=data.status,
        rating=data.rating,
    )
    db.add(book)
    await db.commit()
    await db.refresh(book)
    await _log(db, admin, "新增图书", book.title, f"库存 {book.stock}/{book.total}")
    cats = await category_map(db)
    return book_out(book, cats.get(book.category_id, ""))


@router.put("/books/{book_id}", response_model=BookOut)
async def update_book(book_id: int, data: BookIn, admin: AdminUser, db: DbSession):
    book = (await db.execute(select(Book).where(Book.id == book_id))).scalar_one_or_none()
    if not book:
        raise HTTPException(404, "图书不存在")
    if data.isbn and data.isbn != book.isbn:
        exist = (await db.execute(select(Book).where(Book.isbn == data.isbn, Book.id != book_id))).first()
        if exist:
            raise HTTPException(400, "ISBN 已被其他图书占用")
        book.isbn = data.isbn
    total = data.total if data.total is not None else book.total
    if data.stock > total:
        raise HTTPException(400, "可借数量不能大于馆藏总量")
    book.title = data.title
    book.author = data.author
    book.category_id = data.category_id
    book.publisher = data.publisher
    book.publish_date = data.publish_date
    book.stock = data.stock
    book.total = total
    book.cover = data.cover
    book.description = data.description
    if data.ebook_path:
        book.ebook_path = data.ebook_path
    book.status = data.status
    book.rating = data.rating
    await db.commit()
    await db.refresh(book)
    await _log(db, admin, "编辑图书", book.title, "")
    cats = await category_map(db)
    return book_out(book, cats.get(book.category_id, ""))


@router.post("/books/{book_id}/toggle")
async def toggle_book(book_id: int, admin: AdminUser, db: DbSession):
    book = (await db.execute(select(Book).where(Book.id == book_id))).scalar_one_or_none()
    if not book:
        raise HTTPException(404, "图书不存在")
    book.status = not book.status
    await db.commit()
    await _log(db, admin, "上架" if book.status else "下架", book.title, "仅在读者端隐藏，历史借阅记录保留")
    return {"status": book.status}


@router.get("/categories", response_model=list[CategoryNode])
async def admin_categories(db: DbSession, admin: AdminUser):
    cats = (await db.execute(select(Category).order_by(Category.sort, Category.id))).scalars().all()
    counts = dict(
        (await db.execute(select(Book.category_id, func.count(Book.id)).group_by(Book.category_id))).all()
    )
    nodes = {
        c.id: CategoryNode(
            id=c.id, name=c.name, description=c.description, parent_id=c.parent_id, sort=c.sort, book_count=counts.get(c.id, 0)
        )
        for c in cats
    }
    roots = []
    for node in nodes.values():
        if node.parent_id and node.parent_id in nodes:
            nodes[node.parent_id].children.append(node)
        else:
            roots.append(node)
    for root in roots:
        root.book_count += sum(child.book_count for child in root.children)
    return roots


@router.post("/categories", status_code=201)
async def create_category(data: CategoryIn, admin: AdminUser, db: DbSession):
    exist = (await db.execute(select(Category).where(Category.name == data.name))).first()
    if exist:
        raise HTTPException(400, "分类名称已存在")
    cat = Category(**data.model_dump())
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    await _log(db, admin, "新增分类", cat.name, "")
    return {"id": cat.id}


@router.put("/categories/{category_id}")
async def update_category(category_id: int, data: CategoryIn, admin: AdminUser, db: DbSession):
    cat = (await db.execute(select(Category).where(Category.id == category_id))).scalar_one_or_none()
    if not cat:
        raise HTTPException(404, "分类不存在")
    exist = (await db.execute(select(Category).where(Category.name == data.name, Category.id != category_id))).first()
    if exist:
        raise HTTPException(400, "分类名称已存在")
    if data.parent_id == category_id:
        raise HTTPException(400, "不能将分类设为自己的上级")
    cat.name = data.name
    cat.description = data.description
    cat.parent_id = data.parent_id
    cat.sort = data.sort
    await db.commit()
    await _log(db, admin, "编辑分类", cat.name, "")
    return {"ok": True}


@router.delete("/categories/{category_id}")
async def delete_category(category_id: int, admin: AdminUser, db: DbSession):
    cat = (await db.execute(select(Category).where(Category.id == category_id))).scalar_one_or_none()
    if not cat:
        raise HTTPException(404, "分类不存在")
    used = (await db.execute(select(func.count(Book.id)).where(Book.category_id == category_id))).scalar_one()
    if used:
        raise HTTPException(400, "该分类下仍有图书，无法删除")
    child = (await db.execute(select(func.count(Category.id)).where(Category.parent_id == category_id))).scalar_one()
    if child:
        raise HTTPException(400, "请先删除该分类的子分类")
    name = cat.name
    await db.delete(cat)
    await db.commit()
    await _log(db, admin, "删除分类", name, "")
    return {"ok": True}


@router.get("/borrows", response_model=list[BorrowOut])
async def admin_borrows(
    db: DbSession,
    admin: AdminUser,
    status_filter: str = Query("", alias="status"),
    q: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    await refresh_overdue(db)
    stmt = select(Borrow)
    if status_filter and status_filter != "all":
        stmt = stmt.where(Borrow.status == status_filter)
    if q.strip():
        kw = f"%{q.strip()}%"
        uid = (await db.execute(select(User.id).where(User.username.like(kw) | User.real_name.like(kw)))).scalars().all()
        bid = (await db.execute(select(Book.id).where(Book.title.like(kw)))).scalars().all()
        stmt = stmt.where(or_(Borrow.user_name.like(kw), Borrow.user_id.in_(uid or [-1]), Borrow.book_id.in_(bid or [-1])))
    total_stmt = stmt
    rows = (
        await db.execute(
            total_stmt.order_by(Borrow.create_time.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).scalars().all()
    books = {b.id: b for b in (await db.execute(select(Book))).scalars().all()}
    cats = await category_map(db)
    return [
        borrow_out(r, books.get(r.book_id), cats.get(books[r.book_id].category_id, "") if r.book_id in books else "")
        for r in rows
    ]


@router.post("/borrows/manual", response_model=BorrowOut)
async def manual_borrow(user_id: int, book_id: int, admin: AdminUser, db: DbSession):
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    book = (await db.execute(select(Book).where(Book.id == book_id))).scalar_one_or_none()
    if not user or not book:
        raise HTTPException(404, "用户或图书不存在")
    borrow = await create_borrow(db, user, book)
    borrow.remark = f"管理员 {admin.username} 代办"
    await db.commit()
    await _log(db, admin, "代办借阅", f"{user.username} · {book.title}", "")
    cats = await category_map(db)
    return borrow_out(borrow, book, cats.get(book.category_id, ""))


@router.post("/borrows/{borrow_id}/approve", response_model=BorrowOut)
async def approve(borrow_id: int, admin: AdminUser, db: DbSession):
    borrow = (await db.execute(select(Borrow).where(Borrow.id == borrow_id))).scalar_one_or_none()
    if not borrow:
        raise HTTPException(404, "借阅申请不存在")
    book = (await db.execute(select(Book).where(Book.id == borrow.book_id))).scalar_one()
    borrow = await approve_borrow(db, borrow, book)
    await _log(db, admin, "确认借出", f"{borrow.user_name} · {book.title}", "")
    cats = await category_map(db)
    return borrow_out(borrow, book, cats.get(book.category_id, ""))


@router.post("/borrows/{borrow_id}/reject", response_model=BorrowOut)
async def reject(borrow_id: int, admin: AdminUser, db: DbSession, reason: str = ""):
    borrow = (await db.execute(select(Borrow).where(Borrow.id == borrow_id))).scalar_one_or_none()
    if not borrow:
        raise HTTPException(404, "借阅申请不存在")
    book = (await db.execute(select(Book).where(Book.id == borrow.book_id))).scalar_one()
    borrow = await reject_borrow(db, borrow, reason)
    await _log(db, admin, "驳回申请", f"{borrow.user_name} · {book.title}", reason)
    cats = await category_map(db)
    return borrow_out(borrow, book, cats.get(book.category_id, ""))


@router.post("/borrows/{borrow_id}/return", response_model=BorrowOut)
async def admin_return(borrow_id: int, admin: AdminUser, db: DbSession):
    borrow = (await db.execute(select(Borrow).where(Borrow.id == borrow_id))).scalar_one_or_none()
    if not borrow:
        raise HTTPException(404, "借阅记录不存在")
    book = (await db.execute(select(Book).where(Book.id == borrow.book_id))).scalar_one()
    borrow = await confirm_return(db, borrow, book)
    await _log(db, admin, "确认归还", f"{borrow.user_name} · {book.title}", "")
    cats = await category_map(db)
    return borrow_out(borrow, book, cats.get(book.category_id, ""))


@router.get("/users", response_model=list[UserAdminOut])
async def admin_users(
    db: DbSession, admin: AdminUser, q: str = "", page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)
):
    stmt = select(User)
    if q.strip():
        kw = f"%{q.strip()}%"
        stmt = stmt.where(or_(User.username.like(kw), User.email.like(kw), User.real_name.like(kw), User.phone.like(kw)))
    rows = (
        await db.execute(stmt.order_by(User.id.desc()).offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()
    active = dict(
        (
            await db.execute(
                select(Borrow.user_id, func.count(Borrow.id))
                .where(Borrow.status.in_(["borrowed", "overdue", "returning", "pending"]))
                .group_by(Borrow.user_id)
            )
        ).all()
    )
    total = dict((await db.execute(select(Borrow.user_id, func.count(Borrow.id)).group_by(Borrow.user_id))).all())
    return [
        UserAdminOut(
            **UserAdminOut.model_validate(u).model_dump(exclude={"borrow_active", "borrow_total"}),
            borrow_active=active.get(u.id, 0),
            borrow_total=total.get(u.id, 0),
        )
        for u in rows
    ]


@router.patch("/users/{user_id}")
async def update_user(user_id: int, admin: AdminUser, db: DbSession, role: str | None = None, status_: bool | None = Query(None, alias="status")):
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(404, "用户不存在")
    if role:
        if role not in ("user", "admin"):
            raise HTTPException(400, "角色只能是 user 或 admin")
        user.role = role
    if status_ is not None:
        user.status = status_
    await db.commit()
    await _log(db, admin, "调整账号", user.username, f"role={user.role}, status={user.status}")
    return {"ok": True}


@router.get("/stats/overview", response_model=StatsOverview)
async def stats_overview(db: DbSession, admin: AdminUser):
    await refresh_overdue(db)
    return await stats_service.overview(db)


@router.get("/stats/categories", response_model=list[NameValue])
async def stats_categories(db: DbSession, admin: AdminUser):
    return await stats_service.category_distribution(db)


@router.get("/stats/trend", response_model=list[TrendPoint])
async def stats_trend(db: DbSession, admin: AdminUser, days: int = Query(7, ge=3, le=30)):
    return await stats_service.borrow_trend(db, days)


@router.get("/stats/top-books", response_model=list[TopBook])
async def stats_top(db: DbSession, admin: AdminUser, limit: int = Query(8, ge=1, le=20)):
    return await stats_service.top_books(db, limit)


@router.get("/stats/reading")
async def stats_reading(db: DbSession, admin: AdminUser):
    return await stats_service.reading_stats(db)


@router.get("/logs", response_model=list[OperationLogOut])
async def admin_logs(db: DbSession, admin: AdminUser, limit: int = Query(20, ge=1, le=100)):
    rows = (await db.execute(select(OperationLog).order_by(OperationLog.id.desc()).limit(limit))).scalars().all()
    return [OperationLogOut.model_validate(r) for r in rows]


@router.get("/search-logs")
async def admin_search_logs(db: DbSession, admin: AdminUser, limit: int = Query(20, ge=1, le=100)):
    rows = (await db.execute(select(SearchLog).order_by(SearchLog.id.desc()).limit(limit))).scalars().all()
    return [
        {"id": r.id, "query": r.query, "mode": r.mode, "result_count": r.result_count, "create_time": r.create_time}
        for r in rows
    ]


@router.post("/upload/image")
async def upload_image(admin: AdminUser, file: UploadFile = File(...)):
    suffix = Path(file.filename or "cover.jpg").suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        raise HTTPException(400, "仅支持 jpg/png/webp/gif 图片")
    name = f"{uuid.uuid4().hex}{suffix}"
    dest = DATA_DIR / "uploads" / name
    dest.write_bytes(await file.read())
    return {"url": f"/static/uploads/{name}"}


@router.post("/upload/ebook")
async def upload_ebook(admin: AdminUser, file: UploadFile = File(...)):
    suffix = Path(file.filename or "book.txt").suffix.lower()
    if suffix not in {".txt", ".md"}:
        raise HTTPException(400, "电子书请上传 txt 或 md 文本")
    name = f"{uuid.uuid4().hex}{suffix}"
    dest = DATA_DIR / "ebooks" / name
    dest.write_bytes(await file.read())
    return {"path": f"data/ebooks/{name}"}
