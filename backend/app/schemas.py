from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=64)
    email: EmailStr
    phone: str = Field(default="", max_length=20)
    real_name: str = Field(default="", max_length=20)


class LoginIn(BaseModel):
    account: str
    password: str


class UserOut(ORMModel):
    id: int
    username: str
    email: str
    phone: str
    real_name: str
    role: str
    status: bool
    avatar: str
    create_time: datetime | None = None


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    phone: str | None = None
    real_name: str | None = None
    avatar: str | None = None


class PasswordUpdate(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=64)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class CategoryIn(BaseModel):
    name: str = Field(max_length=50)
    description: str = ""
    parent_id: int | None = None
    sort: int = 0


class CategoryNode(ORMModel):
    id: int
    name: str
    description: str
    parent_id: int | None
    sort: int
    book_count: int = 0
    children: list["CategoryNode"] = []


class BookIn(BaseModel):
    title: str
    author: str = ""
    isbn: str = ""
    category_id: int | None = None
    publisher: str = ""
    publish_date: date | None = None
    stock: int = 1
    total: int | None = None
    cover: str = ""
    description: str = ""
    ebook_path: str = ""
    status: bool = True
    rating: float = 4.5


class BookOut(ORMModel):
    id: int
    title: str
    author: str
    isbn: str
    category_id: int | None
    category_name: str = ""
    publisher: str
    publish_date: date | None
    stock: int
    total: int
    cover: str
    description: str
    borrow_count: int
    rating: float
    status: bool
    has_ebook: bool = False


class BookPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[BookOut]


class BorrowIn(BaseModel):
    book_id: int


class BorrowOut(ORMModel):
    id: int
    user_id: int
    user_name: str
    book_id: int
    book_title: str = ""
    book_author: str = ""
    book_cover: str = ""
    category_name: str = ""
    borrow_date: datetime
    due_date: datetime
    return_date: datetime | None
    status: str
    overdue_days: int = 0
    remaining_days: int = 0


class StatsOverview(BaseModel):
    book_total: int
    book_titles: int
    category_total: int
    user_total: int
    borrow_active: int
    borrow_today: int
    borrow_month: int
    overdue_count: int
    ebook_total: int
    favorite_total: int


class TrendPoint(BaseModel):
    date: str
    count: int


class NameValue(BaseModel):
    name: str
    value: int


class TopBook(BaseModel):
    id: int
    title: str
    author: str
    count: int


class AiSearchIn(BaseModel):
    query: str
    limit: int = 8


class AiSearchItem(BaseModel):
    book: BookOut
    score: float
    reason: str = ""


class AiSearchOut(BaseModel):
    query: str
    mode: str
    intent: dict
    items: list[AiSearchItem]
    elapsed_ms: int
    fallback: bool = False
    message: str = ""


class ChatIn(BaseModel):
    message: str
    history: list[dict] = []


class ChatOut(BaseModel):
    answer: str
    mode: str
    references: list[str] = []


class ReadProgressIn(BaseModel):
    last_page: int = 0
    total_pages: int = 0
    seconds: int = 0


class ReadProgressOut(ORMModel):
    book_id: int
    last_page: int
    total_pages: int
    read_seconds: int
    update_time: datetime | None = None


class EbookOut(BaseModel):
    book_id: int
    title: str
    pages: list[str]
    total_pages: int


class UserAdminOut(UserOut):
    borrow_active: int = 0
    borrow_total: int = 0


class OperationLogOut(ORMModel):
    id: int
    operator: str
    action: str
    target: str
    detail: str
    create_time: datetime


CategoryNode.model_rebuild()
