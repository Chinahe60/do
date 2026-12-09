from collections import defaultdict

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Book, Borrow, Favorite, ReadingRecord


async def _interaction_matrix(db: AsyncSession) -> tuple[dict[int, int], dict[int, int], np.ndarray]:
    users = (await db.execute(select(Borrow.user_id, Borrow.book_id))).all()
    favorites = (await db.execute(select(Favorite.user_id, Favorite.book_id))).all()
    readings = (await db.execute(select(ReadingRecord.user_id, ReadingRecord.book_id, ReadingRecord.read_seconds))).all()

    weights: dict[tuple[int, int], float] = defaultdict(float)
    for u, b in users:
        weights[(u, b)] = max(weights[(u, b)], 1.0)
    for u, b in favorites:
        weights[(u, b)] = max(weights[(u, b)], 0.8)
    for u, b, sec in readings:
        if sec and sec > 0:
            weights[(u, b)] = max(weights[(u, b)], 0.6)

    item_index: dict[int, int] = {}
    user_index: dict[int, int] = {}
    for (u, b) in weights:
        item_index.setdefault(b, len(item_index))
        user_index.setdefault(u, len(user_index))

    matrix = np.zeros((len(item_index), len(user_index)), dtype=np.float32)
    for (u, b), w in weights.items():
        matrix[item_index[b], user_index[u]] = w
    return item_index, user_index, matrix


def _cosine_rows(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    normalized = matrix / norms
    return normalized @ normalized.T


def _top_categories(book_map: dict[int, Book], owned_ids: list[int]) -> dict[int, int]:
    counter: dict[int, int] = defaultdict(int)
    for bid in owned_ids:
        book = book_map.get(bid)
        if book and book.category_id:
            counter[book.category_id] += 1
    return counter


async def recommend_for_user(db: AsyncSession, user_id: int, limit: int = 10) -> list[dict]:
    books = (await db.execute(select(Book).where(Book.status.is_(True)))).scalars().all()
    book_map = {b.id: b for b in books}
    if not book_map:
        return []

    item_index, user_index, matrix = await _interaction_matrix(db)
    sim = _cosine_rows(matrix) if matrix.size else np.zeros((0, 0))
    target = user_index.get(user_id)
    scores: dict[int, float] = {}

    if target is not None and sim.size:
        user_vec = matrix[:, target]
        if user_vec.sum() > 0:
            item_scores = sim @ user_vec
            for item_id, idx in item_index.items():
                scores[item_id] = float(item_scores[idx])

    own_rows = await db.execute(
        select(Borrow.book_id).where(Borrow.user_id == user_id),
    )
    owned = set(own_rows.scalars().all())
    owned |= set((await db.execute(select(Favorite.book_id).where(Favorite.user_id == user_id))).scalars().all())
    cat_pref = _top_categories(book_map, list(owned))

    candidates = []
    for bid, score in scores.items():
        if bid in owned or bid not in book_map:
            continue
        book = book_map[bid]
        if book.stock <= 0:
            continue
        score += 0.35 * cat_pref.get(book.category_id, 0)
        candidates.append((score, book))

    result: list[dict] = []
    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        for score, book in candidates[:limit]:
            reason = "相似读者也在读 · 与你的兴趣分类相近" if cat_pref.get(book.category_id) else "读过同类图书的读者也在借"
            if score < 0.05:
                reason = "与你的阅读兴趣分类相近"
            result.append({"book": book, "score": round(score, 4), "reason": reason, "mode": "cf"})

    if len(result) < limit:
        hot = sorted(
            (b for b in books if b.id not in owned and b.stock > 0 and b.id not in {r["book"].id for r in result}),
            key=lambda b: (
                cat_pref.get(b.category_id, 0) * 10 + b.borrow_count + b.rating,
            ),
            reverse=True,
        )
        for book in hot[: limit - len(result)]:
            reason = "热门借阅 · 与你关注的分类相近" if cat_pref.get(book.category_id) else "全馆热门借阅榜"
            result.append({"book": book, "score": 0.0, "reason": reason, "mode": "hot"})

    return result


async def similar_books(db: AsyncSession, book_id: int, limit: int = 6) -> list[dict]:
    item_index, user_index, matrix = await _interaction_matrix(db)
    books = {b.id: b for b in (await db.execute(select(Book).where(Book.status.is_(True)))).scalars().all()}
    base = books.get(book_id)
    if book_id not in item_index or not matrix.size:
        return []
    sim = _cosine_rows(matrix)
    idx = item_index[book_id]
    row = sim[idx].copy()
    row[idx] = -1

    candidates: list[tuple[float, Book]] = []
    for bid, i in item_index.items():
        if bid == book_id or bid not in books or books[bid].stock <= 0:
            continue
        score = float(row[i])
        if base and books[bid].category_id == base.category_id:
            score += 0.4
        if score > 0:
            candidates.append((score, books[bid]))

    candidates.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            "book": book,
            "score": round(score, 3),
            "reason": "同分类高分馆藏" if base and book.category_id == base.category_id else "读过同一批书的读者也借过",
            "mode": "cf",
        }
        for score, book in candidates[:limit]
    ]
