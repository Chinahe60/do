from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, or_, select

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.schemas import LoginIn, PasswordUpdate, RegisterIn, TokenOut, UserOut, UserUpdate

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=TokenOut, status_code=201)
async def register(data: RegisterIn, db: DbSession):
    exists = (await db.execute(select(User).where(or_(User.username == data.username, User.email == data.email)))).first()
    if exists:
        raise HTTPException(status.BAD_REQUEST, "用户名或邮箱已被注册")

    user = User(
        username=data.username,
        password=hash_password(data.password),
        email=data.email,
        phone=data.phone,
        real_name=data.real_name or data.username,
        role="user",
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    token = create_access_token(user.id, user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenOut)
async def login(data: LoginIn, db: DbSession):
    stmt = select(User).where(or_(User.username == data.account, User.email == data.account))
    user = (await db.execute(stmt)).scalar_one_or_none()
    if not user or not verify_password(data.password, user.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "账号或密码错误")
    if not user.status:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "账号已被禁用，请联系管理员")
    token = create_access_token(user.id, user.role)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return UserOut.model_validate(user)


@router.put("/me", response_model=UserOut)
async def update_me(data: UserUpdate, user: CurrentUser, db: DbSession):
    if data.email and data.email != user.email:
        conflict = (await db.execute(select(User).where(User.email == data.email, User.id != user.id))).first()
        if conflict:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "邮箱已被占用")
        user.email = data.email
    if data.phone is not None:
        user.phone = data.phone
    if data.real_name is not None:
        user.real_name = data.real_name
    if data.avatar is not None:
        user.avatar = data.avatar
    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)


@router.put("/password", response_model=UserOut)
async def change_password(data: PasswordUpdate, user: CurrentUser, db: DbSession):
    if not verify_password(data.old_password, user.password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "原密码不正确")
    user.password = hash_password(data.new_password)
    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/summary")
async def summary(user: CurrentUser, db: DbSession):
    from app.models import Borrow, Favorite, ReadingRecord

    active = (
        await db.execute(
            select(func.count(Borrow.id)).where(
                Borrow.user_id == user.id, Borrow.status.in_(["borrowed", "overdue", "returning", "pending"])
            )
        )
    ).scalar_one()
    overdue = (
        await db.execute(select(func.count(Borrow.id)).where(Borrow.user_id == user.id, Borrow.status == "overdue"))
    ).scalar_one()
    favorites = (await db.execute(select(func.count(Favorite.id)).where(Favorite.user_id == user.id))).scalar_one()
    read_seconds = (
        await db.execute(select(func.coalesce(func.sum(ReadingRecord.read_seconds), 0)).where(ReadingRecord.user_id == user.id))
    ).scalar_one()
    return {"active": active, "overdue": overdue, "favorites": favorites, "read_minutes": int(read_seconds // 60)}
