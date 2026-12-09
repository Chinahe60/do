import random
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import DATA_DIR, settings
from app.core.security import hash_password
from app.models import Book, Borrow, Category, ChatLog, Favorite, ReadingRecord, SearchLog, User

CATEGORIES = [
    ("计算机与技术", "程序设计、人工智能、网络与系统开发", None, 1),
    ("程序设计", "编程语言、算法、数据库与后端开发", "计算机与技术", 2),
    ("人工智能", "机器学习、深度学习与智能应用", "计算机与技术", 3),
    ("网络与系统", "网络协议、操作系统与底层原理", "计算机与技术", 4),
    ("文学", "中外小说、散文、诗歌与文学评论", None, 5),
    ("小说", "中外长篇小说与类型文学", "文学", 6),
    ("诗词与评论", "古典诗词与文学批评", "文学", 7),
    ("历史", "中国史、世界史与历史文化", None, 8),
    ("经济管理", "经济学、管理学与商业实务", None, 9),
    ("数学", "高等数学、线性代数与概率统计", None, 10),
    ("外语", "英语听说读写与第二外语", None, 11),
    ("心理与成长", "心理学、情绪管理与个人成长", None, 12),
    ("科普", "自然科学与前沿科技普及读物", None, 13),
    ("考试与升学", "考研、公考、四六级与职业资格", None, 14),
    ("艺术生活", "艺术设计、摄影、音乐与生活美学", None, 15),
]

BOOKS = [
    ("Python 编程从入门到实践", "Eric Matthes", "程序设计", "人民邮电出版社", 2020, 6, "以项目驱动的方式讲解 Python 基础语法、数据结构与 Web 应用开发，适合零基础读者边学边练。"),
    ("流畅的 Python", "Luciano Ramalho", "程序设计", "人民邮电出版社", 2022, 4, "深入讲解 Python 数据模型、函数式特性与并发编程，帮助有基础的读者写出更地道的代码。"),
    ("算法导论", "Thomas H. Cormen", "程序设计", "机械工业出版社", 2019, 5, "系统介绍排序、图算法、动态规划与复杂度分析，是算法学习的经典教材。"),
    ("深入理解计算机系统", "Randal E. Bryant", "网络与系统", "机械工业出版社", 2021, 4, "从程序员视角讲解处理器、存储器、链接与并发，理解程序在机器上的真实运行方式。"),
    ("人工智能：一种现代的方法", "Stuart Russell", "人工智能", "清华大学出版社", 2018, 3, "覆盖搜索、知识表示、机器学习与自然语言处理的 AI 经典教材，理论体系完整。"),
    ("计算机网络：自顶向下方法", "James F. Kurose", "网络与系统", "机械工业出版社", 2020, 4, "以应用层为起点逐层讲解网络协议，配合大量案例理解 TCP/IP 与网络安全。"),
    ("数据库系统概念", "Abraham Silberschatz", "程序设计", "机械工业出版社", 2019, 3, "讲解关系模型、SQL、事务与索引设计，是数据库课程的标准参考书。"),
    ("设计数据密集型应用", "Martin Kleppmann", "程序设计", "中国电力出版社", 2022, 3, "讨论分布式系统、存储引擎与数据一致性，适合进阶后端开发者阅读。"),

    ("活着", "余华", "小说", "作家出版社", 2012, 6, "以福贵的一生讲述普通人在时代变迁中的坚韧与苦难，语言克制而有力。"),
    ("平凡的世界", "路遥", "小说", "北京十月文艺出版社", 2017, 5, "描绘陕北青年在改革年代中的奋斗与情感，展现平凡生活的重量。"),
    ("百年孤独", "加西亚·马尔克斯", "小说", "南海出版公司", 2017, 4, "魔幻现实主义代表作，讲述布恩迪亚家族七代人的孤独与宿命。"),
    ("围城", "钱锺书", "小说", "人民文学出版社", 2018, 4, "以方鸿渐的经历讽刺知识分子的处境，语言幽默犀利。"),
    ("白夜行", "东野圭吾", "小说", "南海出版公司", 2013, 5, "一桩命案牵出的双线人生，推理与人性交织的长篇小说。"),
    ("月亮与六便士", "毛姆", "小说", "上海译文出版社", 2019, 3, "以画家高更为原型，讨论理想、世俗与艺术追求的冲突。"),
    ("人间词话", "王国维", "诗词与评论", "中华书局", 2016, 2, "以境界说评析历代词作，是中国古典文学批评的重要著作。"),

    ("中国通史", "吕思勉", "历史", "中华书局", 2015, 4, "从上古到近代梳理中国历史脉络，兼具学术性与可读性。"),
    ("万历十五年", "黄仁宇", "历史", "生活·读书·新知三联书店", 2017, 4, "以 1587 年为切口分析明代政治制度与人物命运，开创大历史写法。"),
    ("全球通史", "斯塔夫里阿诺斯", "历史", "北京大学出版社", 2018, 3, "从人类起源讲到当代世界，建立全球视角的历史框架。"),
    ("枪炮、病菌与钢铁", "贾雷德·戴蒙德", "历史", "中信出版社", 2020, 3, "从地理与生态角度解释文明发展的差异，跨学科视野开阔。"),

    ("经济学原理", "曼昆", "经济管理", "北京大学出版社", 2020, 5, "用生活案例讲解供求、市场与宏观政策，是经济学入门的经典教材。"),
    ("管理学", "斯蒂芬·罗宾斯", "经济管理", "中国人民大学出版社", 2019, 3, "系统介绍计划、组织、领导与控制职能，配套案例丰富。"),
    ("金融学", "兹维·博迪", "经济管理", "中国人民大学出版社", 2018, 3, "从货币时间价值到资本市场，构建金融分析的基本框架。"),
    ("精益创业", "埃里克·莱斯", "经济管理", "中信出版社", 2019, 2, "以最小可行产品与验证式学习降低创业试错成本。"),

    ("高等数学（上册）", "同济大学数学系", "数学", "高等教育出版社", 2021, 8, "涵盖极限、导数、积分与微分方程，是国内高校通用教材。"),
    ("线性代数", "同济大学数学系", "数学", "高等教育出版社", 2020, 6, "讲解矩阵、行列式、特征值与线性方程组，配套习题充足。"),
    ("概率论与数理统计", "盛骤", "数学", "高等教育出版社", 2019, 6, "系统讲解随机变量、参数估计与假设检验，适合课程学习。"),

    ("新概念英语（第二册）", "L.G. Alexander", "外语", "外语教学与研究出版社", 2019, 6, "以短篇课文训练语法与句型，适合作为英语自学主线。"),
    ("剑桥雅思真题集", "剑桥大学出版社", "外语", "外语教学与研究出版社", 2022, 4, "收录历年雅思真题，附答案解析，适合备考听力与阅读。"),
    ("英语写作手册", "威廉·斯特伦克", "外语", "外语教学与研究出版社", 2018, 3, "讲解英文写作的简洁原则与常见错误，学术写作入门必读。"),

    ("被讨厌的勇气", "岸见一郎", "心理与成长", "机械工业出版社", 2019, 5, "以对话体介绍阿德勒心理学，讨论自我接纳与人际关系。"),
    ("非暴力沟通", "马歇尔·卢森堡", "心理与成长", "华夏出版社", 2018, 4, "通过观察、感受、需要与请求四个步骤改善沟通方式。"),
    ("认知觉醒", "周岭", "心理与成长", "人民邮电出版社", 2021, 3, "从脑科学角度解释学习与行动力，给出可执行的成长方法。"),

    ("时间简史", "史蒂芬·霍金", "科普", "湖南科学技术出版社", 2018, 4, "讲述宇宙起源、黑洞与时间本质，是影响深远的科普经典。"),
    ("万物简史", "比尔·布莱森", "科普", "接力出版社", 2019, 3, "以幽默笔法串联物理、化学与生物学的科学发现史。"),
    ("人类简史", "尤瓦尔·赫拉利", "科普", "中信出版社", 2017, 5, "从认知革命到科学革命，重新讲述人类文明的演进逻辑。"),
    ("数学之美", "吴军", "科普", "人民邮电出版社", 2020, 3, "用通俗语言讲解搜索、翻译与机器学习背后的数学思想。"),

    ("考研英语真题解析", "张剑", "考试与升学", "外语教学与研究出版社", 2023, 5, "逐题解析历年考研英语真题，总结高频考点与解题思路。"),
    ("考研数学复习全书", "李永乐", "考试与升学", "国家开放大学出版社", 2023, 5, "覆盖高等数学、线性代数与概率统计的考研核心题型。"),
    ("公务员考试行测真题", "华图教育", "考试与升学", "中国社会科学出版社", 2023, 4, "按模块整理行测真题与解题技巧，适合系统刷题。"),

    ("写给大家看的设计书", "Robin Williams", "艺术生活", "人民邮电出版社", 2019, 3, "讲解对比、重复、对齐与亲密性四大设计原则，入门友好。"),
    ("摄影构图学", "本·克莱门茨", "艺术生活", "中国摄影出版社", 2018, 2, "从取景、光线与构图讲起，帮助读者建立画面意识。"),
]

EBOOK_TEMPLATE = """{title}

作者：{author}　｜　分类：{category}

{description}

[[PAGE]]
第一章　为什么读这本书

在大学里，读书是最划算的自我投资。一本好书可以把别人十年摸索的经验压缩成几个晚上的阅读。{title}之所以值得放在阅览室最显眼的位置，是因为它既有完整的知识框架，也有可以立刻上手的练习路径。

阅读时不妨先看目录，判断作者的组织逻辑；再挑一章最感兴趣的内容精读，最后回到开头补齐背景。这样读，比从头到尾硬啃更有效率。

[[PAGE]]
第二章　核心内容导读

{description}

理解这一主题，需要抓住三个层次：概念是什么、为什么成立、在什么场景下使用。很多读者只停留在第一层，于是"看懂了却用不出来"。建议每读完一节，用自己的话写三句总结，并找一个现实例子验证。

[[PAGE]]
第三章　把知识变成能力

知识只有被使用才会变成能力。读完本章后，可以尝试做三件事：

第一，把书中的方法整理成一页流程图，贴在书桌前；
第二，找一个真实问题，用书里的框架分析一遍；
第三，把结论讲给同学听，讲不清楚的地方就是还没掌握的地方。

[[PAGE]]
第四章　延伸阅读建议

同一主题往往需要多本书交叉阅读。建议搭配同分类下的其他馆藏，先读入门书建立地图，再读经典教材补齐细节，最后读综述类作品形成自己的判断。

图书馆的推荐系统会根据你的借阅与收藏记录，推送相似读者借过的书，可以作为选书的参考。

[[PAGE]]
第五章　阅读札记

书名：{title}
作者：{author}
出版：{publisher}
索书号：{isbn}

我的收获：
我的疑问：
下一步行动：

（本书为演示用电子文本，正式部署时请替换为已授权的电子书资源。）"""


def _make_ebook(book: Book, category_name: str) -> str:
    path = DATA_DIR / "ebooks" / f"{book.isbn.replace('-', '')}.txt"
    if not path.exists():
        path.write_text(
            EBOOK_TEMPLATE.format(
                title=book.title,
                author=book.author,
                category=category_name,
                description=book.description,
                publisher=book.publisher,
                isbn=book.isbn,
            ),
            encoding="utf-8",
        )
    return f"data/ebooks/{path.name}"


async def seed_database(db: AsyncSession) -> None:
    has_users = (await db.execute(select(func.count(User.id)))).scalar_one()
    if has_users:
        return

    cat_map: dict[str, Category] = {}
    for name, desc, parent_name, sort in CATEGORIES:
        parent = cat_map.get(parent_name) if parent_name else None
        cat = Category(name=name, description=desc, parent_id=parent.id if parent else None, sort=sort)
        db.add(cat)
        await db.flush()
        cat_map[name] = cat

    cat_rows = (await db.execute(select(Category))).scalars().all()
    cat_by_name = {c.name: c for c in cat_rows}

    for i, (title, author, cat, publisher, year, total, desc) in enumerate(BOOKS, start=1):
        book = Book(
            title=title,
            author=author,
            isbn=f"978-7-{1000 + i}-{i:04d}-{i % 10}",
            category_id=cat_by_name[cat].id,
            publisher=publisher,
            publish_date=datetime(year, (i % 12) + 1, (i % 27) + 1).date(),
            stock=total,
            total=total,
            description=desc,
            rating=round(4.2 + (i % 8) * 0.1, 1),
        )
        db.add(book)
    await db.flush()

    books = (await db.execute(select(Book))).scalars().all()
    cat_name_by_id = {c.id: c.name for c in cat_rows}
    for book in books:
        book.ebook_path = _make_ebook(book, cat_name_by_id[book.category_id])

    admin = User(
        username="admin",
        password=hash_password("admin123456"),
        email="admin@library.edu.cn",
        phone="02300000001",
        real_name="图书管理员",
        role="admin",
    )
    db.add(admin)

    demo_users = [
        ("zhangwei", "张伟", "zhangwei@stu.edu.cn"),
        ("liyan", "李妍", "liyan@stu.edu.cn"),
        ("wangfang", "王芳", "wangfang@stu.edu.cn"),
        ("chenhao", "陈昊", "chenhao@stu.edu.cn"),
        ("sunyue", "孙悦", "sunyue@stu.edu.cn"),
        ("zhaomin", "赵敏", "zhaomin@stu.edu.cn"),
        ("hujing", "胡静", "hujing@stu.edu.cn"),
        ("linxiao", "林晓", "linxiao@stu.edu.cn"),
    ]
    users = []
    for username, real_name, email in demo_users:
        user = User(
            username=username,
            password=hash_password("12345678"),
            email=email,
            phone=f"1380000{random.randint(1000, 9999)}",
            real_name=real_name,
            role="user",
        )
        db.add(user)
        users.append(user)
    await db.flush()

    rng = random.Random(42)
    now = datetime.now()
    borrows: list[Borrow] = []
    active_per_book: dict[int, int] = {}

    interest_profiles = {
        0: ["程序设计", "人工智能", "科普"],
        1: ["小说", "心理与成长"],
        2: ["经济管理", "考试与升学"],
        3: ["程序设计", "数学"],
        4: ["小说", "历史"],
        5: ["外语", "考试与升学"],
        6: ["心理与成长", "科普"],
        7: ["历史", "小说"],
    }
    book_by_cat: dict[str, list[Book]] = {}
    for book in books:
        cat_name = next(c.name for c in cat_rows if c.id == book.category_id)
        book_by_cat.setdefault(cat_name, []).append(book)

    for idx, user in enumerate(users):
        cats = interest_profiles[idx]
        picked: list[Book] = []
        for cat in cats:
            pool = book_by_cat.get(cat, [])
            if pool:
                picked.extend(rng.sample(pool, min(3, len(pool))))
        picked.extend([books[8], books[0]] if idx % 2 == 0 else [books[30], books[5]])
        picked = list(dict.fromkeys(picked))[:6]

        for order, book in enumerate(picked):
            days_ago = rng.randint(3, 85)
            borrow_date = now - timedelta(days=days_ago)
            due_date = borrow_date + timedelta(days=settings.borrow_days)
            is_active = days_ago <= 25 and order < 3 and active_per_book.get(book.id, 0) < 2
            if is_active:
                status = "borrowed"
                return_date = None
                active_per_book[book.id] = active_per_book.get(book.id, 0) + 1
            else:
                status = "returned"
                return_date = min(now, due_date - timedelta(days=rng.randint(1, 12)))
            borrows.append(
                Borrow(
                    user_id=user.id,
                    book_id=book.id,
                    user_name=user.real_name,
                    borrow_date=borrow_date,
                    due_date=due_date,
                    return_date=return_date,
                    status=status,
                    remark="历史数据",
                    create_time=borrow_date,
                )
            )

    overdue_book = books[9]
    overdue = Borrow(
        user_id=users[1].id,
        book_id=overdue_book.id,
        user_name=users[1].real_name,
        borrow_date=now - timedelta(days=52),
        due_date=now - timedelta(days=22),
        status="overdue",
        remark="逾期未还",
        create_time=now - timedelta(days=52),
    )
    borrows.append(overdue)
    active_per_book[overdue_book.id] = active_per_book.get(overdue_book.id, 0) + 1

    for day in range(1, 7):
        for _ in range(rng.randint(1, 3)):
            user = rng.choice(users)
            book = rng.choice(books)
            borrow_date = now - timedelta(days=day, hours=rng.randint(1, 9))
            borrows.append(
                Borrow(
                    user_id=user.id,
                    book_id=book.id,
                    user_name=user.real_name,
                    borrow_date=borrow_date,
                    due_date=borrow_date + timedelta(days=settings.borrow_days),
                    return_date=borrow_date + timedelta(days=rng.randint(1, 3)),
                    status="returned",
                    remark="近期借还记录",
                    create_time=borrow_date,
                )
            )

    for i, user in enumerate(users[2:4]):
        book = books[10 + i]
        borrow_date = now - timedelta(hours=2 + i)
        borrows.append(
            Borrow(
                user_id=user.id,
                book_id=book.id,
                user_name=user.real_name,
                borrow_date=borrow_date,
                due_date=borrow_date + timedelta(days=settings.borrow_days),
                status="borrowed",
                remark="今日借阅",
                create_time=borrow_date,
            )
        )
        active_per_book[book.id] = active_per_book.get(book.id, 0) + 1

    for borrow in borrows:
        db.add(borrow)

    for book in books:
        book.borrow_count = sum(1 for b in borrows if b.book_id == book.id)
        book.stock = max(0, book.total - active_per_book.get(book.id, 0))

    for user in users:
        favs = rng.sample(books, 3)
        for book in favs:
            db.add(Favorite(user_id=user.id, book_id=book.id))

    for idx, user in enumerate(users[:4]):
        for book in books[idx * 3 : idx * 3 + 2]:
            db.add(
                ReadingRecord(
                    user_id=user.id,
                    book_id=book.id,
                    last_page=rng.randint(1, 4),
                    total_pages=5,
                    read_seconds=rng.randint(180, 900),
                )
            )

    samples = [
        ("适合大一读的编程入门书", "llm", 6),
        ("想找一本能提升沟通能力的心理书", "llm", 5),
        ("中国历史 通史", "local", 4),
        ("考研数学怎么准备", "llm", 3),
    ]
    for query, mode, count in samples:
        db.add(SearchLog(user_id=users[0].id, query=query, mode=mode, result_count=count))

    db.add(
        ChatLog(
            user_id=users[0].id,
            question="我最多能借几本书？",
            answer="同一账号在借图书不超过 5 本，单次借期 30 天。",
        )
    )
    await db.commit()

