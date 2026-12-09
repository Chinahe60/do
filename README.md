# 校园个人图书阅览室管理系统

基于《校园个人图书阅览室管理系统》方案实现的可运行系统：纸质借阅与电子阅读统一入口，带协同过滤推荐、AI 语义检索与领域智能助手。

- 读者端：Vue3 H5，**同一套页面自适应手机与电脑**——手机上底部标签栏 + 单列卡片，电脑（≥960px）自动切换为顶部导航 + 宽屏多列布局
- 管理端：Vue3 + Element Plus + ECharts（电脑浏览器使用）
- 服务端：FastAPI + SQLAlchemy（SQLite 开箱即用，可切 MySQL 8.0）
- 算法与 AI：NumPy 协同过滤；大模型语义解析 + 本地降级

## 快速启动（Windows）

首次运行先构建前端（需 Node 18+，仓库不提交 dist）：

```bat
双击 重建前端.bat
```

然后双击 `启动.bat`，或手动：

```bat
cd 图书阅览室系统\backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

浏览器打开：

- 读者端（手机端）：http://127.0.0.1:8000/reader/
- 管理端：http://127.0.0.1:8000/admin/
- 接口文档：http://127.0.0.1:8000/docs

演示账号：

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 管理员 | admin | admin123456 |
| 读者 | zhangwei | 12345678 |
| 读者（其余演示账号） | liyan / wangfang / chenhao / sunyue / zhaomin / hujing / linxiao | 12345678 |

首次启动自动建表并写入演示数据（41 种图书、15 个分类、9 个账号、50+ 条借阅记录）。想重置数据：删除 `backend/data/library.db` 后重启。

## 目录结构

```
图书阅览室系统/
├── backend/                     FastAPI 服务端
│   ├── app/
│   │   ├── core/                配置、JWT、BCrypt
│   │   ├── api/                 认证、图书、借阅、收藏、阅读、推荐、AI、管理端路由
│   │   ├── services/            借还业务、协同过滤、AI 检索与问答、统计
│   │   ├── models.py            9 张业务表
│   │   ├── schemas.py           请求/响应模型
│   │   ├── seed.py              演示数据与电子书生成
│   │   └── main.py              应用入口、静态挂载
│   ├── data/                    SQLite 数据库、电子书、上传封面
│   ├── tests/smoke_test.py      进程内接口冒烟测试
│   └── requirements.txt
├── admin/                       Vue3 管理后台（构建产物在 dist）
├── mobile/                      手机端 H5 读者端（构建产物在 dist）
└── docs/                        设计说明、数据库设计、接口文档、部署手册
```

## 功能对照

读者端：注册登录、关键词与分类检索、AI 语义检索、图书详情、借阅与归还、电子书在线阅读（记录进度）、个性化推荐、相似图书、收藏、借阅记录与个人中心、智能助手问答。

管理端：馆藏运营看板（ECharts）、图书增删改与上下架、分类树维护、借还办理（确认借出/驳回/确认归还/代办借阅）、用户与权限管理、操作日志与检索日志。

服务端：JWT 认证与角色鉴权、库存与借阅同事务、逾期自动标记、协同过滤推荐、语义检索、Function-free 规则问答、统计聚合。

## 关键设计

**借阅规则**：借期 30 天、在借上限 5 本、同书不可重复借、库存借出减一归还加一回补，统一定义在 `app/core/config.py`，可通过 `.env` 调整。

**借还流程**：默认读者自助借阅即时生效（`AUTO_APPROVE_BORROW=true`）；改为 `false` 后变为「读者申请 → 管理员在借还办理页确认」，状态机为 `pending → borrowed → returning → returned`，逾期为 `overdue`。

**协同过滤**：借阅记权重 1.0、收藏 0.8、阅读 0.6，构建物品-用户矩阵，余弦相似度计算物品相似度，再按用户画像加权打分，并叠加兴趣分类偏好；无行为数据时按分类热度与借阅量兜底。实现在 `backend/app/services/recommend_service.py`。

**AI 语义检索**：有 `LLM_API_KEY` 时用大模型把自然语言解析为 `{keywords, category, intent}`，本地对馆藏做语义与关键词混合打分，再让模型为前 N 本生成匹配理由；无 Key 或接口超时时自动降级为本地解析与匹配，前端会提示降级状态，不影响检索主流程。

**智能助手**：先识别「我的在借 / 借阅上限 / 逾期 / 续借 / 电子书 / 开放时间」等个人与规则问题，直接查库回答；其余问题把借阅规则与热门馆藏作为上下文交给大模型，不可用时走规则库兜底。

## 接入大模型

复制 `backend/.env.example` 为 `backend/.env`，填入：

```
LLM_API_KEY=你的Key
LLM_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
LLM_MODEL=doubao-seed-1-6-250615
```

任何 OpenAI 兼容接口（豆包、DeepSeek、通义等）均可，改 `LLM_BASE_URL` 与 `LLM_MODEL` 即可。需要 `aiomysql` 时再切换 `DATABASE_URL` 到 MySQL。

## 前端开发模式

```bat
cd admin && npm install && npm run dev     :: http://127.0.0.1:5174
cd mobile && npm install && npm run dev    :: http://127.0.0.1:5175
```

两个 Vite 工程都已配置 `/api` 代理到 8000 端口；改完执行 `npm run build`，刷新后端页面即可生效（dist 由 FastAPI 挂载）。

## 测试

```bat
cd backend
.venv\Scripts\python.exe tests\smoke_test.py
```

覆盖登录、图书列表、推荐、AI 检索、问答、借阅、电子书、进度、相似推荐、看板统计、分类增删等主链路。

更多说明见 `docs/`：系统设计说明、数据库设计、接口文档、部署与运维手册。
