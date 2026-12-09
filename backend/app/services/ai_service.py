import json
import re
from collections import defaultdict
from datetime import datetime

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Book, Borrow, Category, User

LIBRARY_RULES = """
【借阅规则】
1. 借阅期限：默认 30 天，自借出当日起计算，到期未还记为逾期。
2. 可借上限：同一账号在借图书不超过 5 本（含待确认、逾期未还）。
3. 逾期处理：逾期后系统自动标记为“逾期”，并按每天 0.2 元累计滞纳金（演示规则），需到馆办理归还。
4. 续借：每本书可续借一次，续借延长 30 天，需在到期前办理。
5. 电子书：图书馆已授权的电子书支持在线阅读，不提供下载；阅读进度按账号与图书自动保存。
6. 借阅流程：读者在图书详情页点击“立即借阅”，系统校验库存与上限后生成借阅记录；归还时在我的借阅中点击“归还”。
7. 推荐：首页“为你推荐”基于借阅、收藏与阅读行为计算；行为数据不足时展示分类热门图书。
8. 账号：用户名注册后不可修改，邮箱与手机号可在个人中心修改；账号异常可联系图书管理员。
【服务台信息】
图书馆开放时间：周一至周日 8:00-21:00；服务台位于一楼大厅；咨询电话 023-0000-0000。
"""

STOPWORDS = [
    "有没有", "帮我", "推荐", "找", "想", "要", "看", "阅读", "适合", "一本", "几本", "关于", "方面", "相关",
    "什么", "怎么", "哪本", "可以", "的", "书", "图书", "一下", "我", "你", "请", "能", "有", "和", "与", "或者",
    "学习", "了解", "最好", "比较", "一些", "吗", "呢", "啊", "找找", "搜", "查", "读", "本", "吧",
    "大一", "大二", "新生", "初学", "大学", "求", "想找", "书籍",
]

INTENT_CATEGORY_HINTS = {
    "编程": ["程序设计"],
    "代码": ["程序设计"],
    "程序": ["程序设计"],
    "算法": ["程序设计"],
    "人工智能": ["人工智能"],
    "机器学习": ["人工智能"],
    "深度": ["人工智能"],
    "小说": ["小说"],
    "文学": ["小说", "诗词与评论"],
    "历史": ["历史"],
    "心理": ["心理与成长"],
    "沟通": ["心理与成长"],
    "经济": ["经济管理"],
    "管理": ["经济管理"],
    "数学": ["数学"],
    "英语": ["外语"],
    "考研": ["考试与升学"],
    "公务员": ["考试与升学"],
    "科普": ["科普"],
    "设计": ["艺术生活"],
}


async def llm_chat(messages: list[dict], temperature: float = 0.3, max_tokens: int = 900) -> str | None:
    if not settings.llm_ready:
        return None
    payload = {
        "model": settings.llm_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout) as client:
            resp = await client.post(
                f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


def _extract_json(text: str) -> dict | None:
    if not text:
        return None
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def _bigrams(text: str) -> set[str]:
    clean = re.sub(r"\s+", "", text.lower())
    return {clean[i : i + 2] for i in range(len(clean) - 1)} if len(clean) > 1 else {clean}


def _local_keywords(query: str) -> list[str]:
    text = re.sub(r"[，。！？、,.!?：:；;“”\"（）()《》]+", " ", query)
    tokens = []
    for raw in text.split():
        token = raw
        for word in STOPWORDS:
            token = token.replace(word, " ")
        tokens.extend([t for t in token.split() if t and len(t) >= 2])
    if not tokens:
        tokens = [query.strip()]
    return tokens[:6]


def local_plan(query: str, categories: list[str]) -> dict:
    keywords = _local_keywords(query)
    if re.search(r"(大一|大二|新生|零基础|初学者|入门)", query) and "入门" not in keywords:
        keywords.append("入门")
    category = next((c for c in categories if c and c in query), "")
    if not category:
        for hint, cats in INTENT_CATEGORY_HINTS.items():
            if hint in query:
                category = next((c for c in cats if c in categories), "")
                if category:
                    break
    return {"keywords": keywords[:5], "category": category, "intent": f"查找与“{query}”相关的图书", "source": "local"}


async def plan_query(query: str, categories: list[str]) -> tuple[dict, bool]:
    if not settings.llm_ready:
        return local_plan(query, categories), True
    prompt = (
        "你是校园图书馆的检索意图解析器。把读者的自然语言需求解析为 JSON，字段：\n"
        '{"keywords": 3-5个检索关键词, "category": 命中的馆藏分类名或空字符串, "intent": 一句话概括需求}\n'
        f"可选分类：{'、'.join(categories)}\n只输出 JSON，不要解释。\n读者需求：{query}"
    )
    content = await llm_chat(
        [{"role": "system", "content": "你是严谨的图书检索意图解析器，只输出合法 JSON。"}, {"role": "user", "content": prompt}],
        temperature=0.1,
        max_tokens=300,
    )
    plan = _extract_json(content or "")
    if not plan or "keywords" not in plan:
        return local_plan(query, categories), True
    plan.setdefault("category", "")
    plan.setdefault("intent", query)
    plan["source"] = "llm"
    if not isinstance(plan.get("keywords"), list):
        plan["keywords"] = [str(plan["keywords"])]
    return plan, False


def score_books(books: list[Book], plan: dict, query: str, cat_map: dict[int, str]) -> list[tuple[float, Book]]:
    keywords = [k for k in plan.get("keywords", []) if k]
    category = plan.get("category") or ""
    q_grams = _bigrams(query)
    scored: list[tuple[float, Book]] = []
    for book in books:
        text = f"{book.title} {book.author} {book.description}"
        grams = _bigrams(text)
        overlap = len(q_grams & grams) / (len(q_grams) or 1)
        score = overlap * 50
        for kw in keywords:
            if kw in book.title:
                score += 28
            elif kw in text:
                score += 12
        if category and cat_map.get(book.category_id) == category:
            score += 20
        score += min(book.borrow_count, 40) * 0.15
        scored.append((round(score, 2), book))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


async def semantic_search(db: AsyncSession, query: str, limit: int = 8) -> dict:
    started = datetime.now()
    categories = list((await db.execute(select(Category.name))).scalars().all())
    books = (await db.execute(select(Book).where(Book.status.is_(True)))).scalars().all()
    cats = (await db.execute(select(Category.id, Category.name))).all()
    cat_map = {r[0]: r[1] for r in cats}

    plan, fallback = await plan_query(query, categories)
    keywords = plan.get("keywords") or []
    category_name = plan.get("category") or ""

    pool = books
    if category_name:
        target_ids = {cid for cid, name in cat_map.items() if name == category_name}
        matched = [b for b in books if b.category_id in target_ids]
        if matched:
            pool = matched

    scored = score_books(pool, plan, query, cat_map)
    positive = [(s, b) for s, b in scored if s >= 8][:limit]
    if len(positive) < min(3, len(scored)):
        existing = {b.id for _, b in positive}
        hot = [b for b in sorted(books, key=lambda b: b.borrow_count, reverse=True) if b.id not in existing][: 3 - len(positive)]
        positive.extend([(0.0, b) for b in hot])
    if not positive:
        positive = [(0.0, b) for b in sorted(books, key=lambda b: b.borrow_count, reverse=True)[:limit]]
        plan["intent"] = plan.get("intent") or f"馆藏中未精确匹配“{query}”，展示热门图书"

    reasons = await _reasons(query, [b for _, b in positive], plan) if settings.llm_ready else {}
    items = []
    for score, book in positive:
        items.append(
            {
                "book": book,
                "score": score,
                "reason": reasons.get(book.id) or _template_reason(book, keywords, category_name, cat_map),
            }
        )
    elapsed = int((datetime.now() - started).total_seconds() * 1000)
    return {
        "query": query,
        "mode": "llm" if plan.get("source") == "llm" else "local",
        "intent": plan,
        "items": items,
        "elapsed_ms": elapsed,
        "fallback": fallback,
        "message": "大模型不可用，已降级为关键词+本地语义匹配" if fallback else "",
        "cat_map": cat_map,
    }


def _template_reason(book: Book, keywords: list[str], category: str, cat_map: dict[int, str]) -> str:
    hits = [k for k in keywords if k and (k in book.title or k in book.description)]
    parts = []
    if hits:
        parts.append(f"命中“{'、'.join(hits)}”")
    if category and cat_map.get(book.category_id) == category:
        parts.append(f"属于{category}分类")
    if not parts:
        parts.append("馆藏中语义相关度较高")
    return "；".join(parts)


async def _reasons(query: str, books: list[Book], plan: dict) -> dict[int, str]:
    catalog = "\n".join(f"{b.id}.《{b.title}》{b.author}｜{b.description[:40]}" for b in books)
    prompt = (
        "为下列图书各写一句不超过 30 字的推荐理由，说明为什么符合读者需求。\n"
        '输出 JSON 数组：[{"id": 图书序号, "reason": "理由"}]\n'
        f"读者需求：{query}\n意图：{plan.get('intent','')}\n图书：\n{catalog}"
    )
    content = await llm_chat(
        [{"role": "system", "content": "你是校园图书馆的导读馆员，只输出 JSON。"}, {"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=400,
    )
    if not content:
        return {}
    match = re.search(r"\[.*\]", content, re.S)
    if not match:
        return {}
    try:
        rows = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}
    out = {}
    for row in rows:
        try:
            out[int(row["id"])] = str(row["reason"])[:60]
        except (KeyError, TypeError, ValueError):
            continue
    return out


async def personal_answer(db: AsyncSession, user: User, message: str) -> str | None:
    if re.search(r"(最多|上限|能借|可以借|一次借).*(几本|多少本|本)", message):
        return f"同一账号在借图书不超过 {settings.max_borrow} 本（含待确认与逾期未还），单次借期 {settings.borrow_days} 天。"
    now = datetime.now()
    active = (
        await db.execute(
            select(Borrow, Book)
            .join(Book, Book.id == Borrow.book_id)
            .where(Borrow.user_id == user.id, Borrow.status.in_(["borrowed", "overdue", "returning", "pending"]))
        )
    ).all()

    if re.search(r"(我|本人).*(借|在借|还|逾期|到期)", message) or "借了几本" in message:
        if not active:
            return f"你当前没有在借图书，最多可同时借阅 {settings.max_borrow} 本，借期 {settings.borrow_days} 天。"
        lines = []
        for borrow, book in active:
            if borrow.status == "pending":
                lines.append(f"《{book.title}》：借阅申请待管理员确认")
            elif borrow.status == "returning":
                lines.append(f"《{book.title}》：已申请归还，待管理员确认")
            else:
                remain = (borrow.due_date - now).days
                state = "已逾期" if borrow.status == "overdue" else f"剩余 {remain} 天"
                lines.append(f"《{book.title}》：应还 {borrow.due_date.strftime('%Y-%m-%d')}（{state}）")
        return f"你当前在借/在流程中的图书共 {len(active)} 本：\n" + "\n".join(lines)

    if re.search(r"(能借|可以借|最多).*(几本|多少本|上限)", message):
        return f"同一账号在借图书不超过 {settings.max_borrow} 本（含待确认与逾期未还），单次借期 {settings.borrow_days} 天。"
    if re.search(r"(借多久|借期|期限|几天|多少天)", message):
        return f"借阅期限为 {settings.borrow_days} 天，自借出当日起算；到期前可办理一次续借，每次延长 {settings.borrow_days} 天。"
    if "逾期" in message or "滞纳金" in message:
        return "超过应还日期未归还将自动标记为逾期，系统按每天 0.2 元累计滞纳金（演示规则）；逾期图书需到馆办理归还后才能继续借阅。"
    if "续借" in message:
        return f"每本书可续借一次，延长 {settings.borrow_days} 天，需在原到期日前办理；已逾期图书不可续借。"
    if re.search(r"(电子书|在线阅读|下载)", message):
        return "已授权的电子书在图书详情页点击“在线阅读”即可翻页阅读，阅读进度自动保存；电子书仅支持在线阅读，不提供下载。"
    if re.search(r"(怎么借|如何借|借书流程|怎么还|如何还)", message):
        return "借书：检索或浏览找到图书 → 进入详情页 → 点击“立即借阅”，系统自动校验库存与可借上限。还书：进入“我的-在借图书”点击“归还”，按提示确认即可。"
    if re.search(r"(开放时间|几点|地址|电话|服务台)", message):
        return "图书馆开放时间为周一至周日 8:00-21:00，服务台在一楼大厅，咨询电话 023-0000-0000。"
    return None


async def assistant_answer(db: AsyncSession, user: User, message: str, history: list[dict]) -> dict:
    personal = await personal_answer(db, user, message)
    if personal:
        return {"answer": personal, "mode": "rule", "references": ["借阅规则", "个人借阅记录"]}

    books = (await db.execute(select(Book).where(Book.status.is_(True)).order_by(Book.borrow_count.desc()).limit(40))).scalars().all()
    catalog = "\n".join(f"《{b.title}》{b.author}" for b in books)
    messages = [
        {
            "role": "system",
            "content": (
                "你是校园图书阅览室的智能助手，只回答图书馆规则、借阅流程、馆藏咨询与系统使用方法。"
                "回答简洁、分点、使用中文，不编造馆藏；不确定时提示读者联系管理员或到馆咨询。\n"
                f"{LIBRARY_RULES}\n【热门馆藏参考】\n{catalog}"
            ),
        }
    ]
    for item in history[-6:]:
        if item.get("role") in ("user", "assistant") and item.get("content"):
            messages.append({"role": item["role"], "content": str(item["content"])[:500]})
    messages.append({"role": "user", "content": message})

    content = await llm_chat(messages, temperature=0.5, max_tokens=700)
    if content:
        return {"answer": content, "mode": "llm", "references": ["图书馆借阅规则", "实时馆藏数据"]}

    fallback = _rule_fallback(message)
    return {"answer": fallback, "mode": "rule", "references": ["图书馆借阅规则"]}


def _rule_fallback(message: str) -> str:
    rules = [
        ("借", f"借阅期限 {settings.borrow_days} 天，单账号在借上限 {settings.max_borrow} 本；在图书详情页点击“立即借阅”即可，系统会自动校验库存。"),
        ("还", "在“我的-在借图书”中点击“归还”，按提示确认；逾期图书请到馆服务台办理。"),
        ("逾期", "超过应还日期会标记为逾期，按每天 0.2 元累计滞纳金（演示规则），请尽快归还。"),
        ("推荐", "首页“为你推荐”根据你的借阅、收藏与阅读行为计算相似度，行为不足时展示分类热门。"),
        ("电子书", "电子书支持在线阅读并自动保存进度，不提供下载。"),
        ("账号", "用户名注册后不可修改，邮箱与手机号可在个人中心调整。"),
    ]
    for key, answer in rules:
        if key in message:
            return answer + "\n\n如需更准确的信息，可到一楼服务台咨询管理员。"
    return "这个问题我暂时没有把握回答。你可以问我借阅期限、可借数量、逾期规则、电子书阅读或推荐依据；也可以到一楼服务台咨询图书管理员。"
