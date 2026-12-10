"""
基于大模型的无障碍音乐学习辅助系统 —— 后端服务

单服务形态：FastAPI 同时提供 API 和前端静态页面（dist/），部署在腾讯云轻量服务器。

路由：
    POST /api/chat    问答（RAG 检索 + 通义千问生成）
    GET  /api/health  健康检查
    GET  /api/kb      知识库条目列表（用于页面展示与答辩说明）
"""

import json
import math
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

# 本地开发时从 .env 读取环境变量（线上用 systemd 的 EnvironmentFile）
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

CHAT_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
EMBED_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings"
DEFAULT_MODEL = os.environ.get("QWEN_MODEL", "qwen3.8-flash")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "text-embedding-v4")

TOP_K = 3            # 每次检索注入的知识条目数
MIN_SCORE = 0.30     # 相似度低于这个值就当没检索到，避免硬塞无关内容

app = FastAPI(title="无障碍音乐学习辅助系统 API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============ 知识库加载（进程内常驻，只读一次） ============
KB_ENTRIES = {}
KB_INDEX = []


def _load_kb():
    global KB_ENTRIES, KB_INDEX
    kb_path = DATA_DIR / "kb.json"
    idx_path = DATA_DIR / "kb_index.json"
    if not kb_path.exists():
        return
    kb = json.loads(kb_path.read_text(encoding="utf-8"))
    KB_ENTRIES = {e["id"]: e for e in kb["entries"]}
    if idx_path.exists():
        idx = json.loads(idx_path.read_text(encoding="utf-8"))
        for item in idx["items"]:
            vec = item["vec"]
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            KB_INDEX.append({
                "id": item["id"],
                "topic": item["topic"],
                "category": item["category"],
                "vec": vec,
                "norm": norm,
            })


_load_kb()

# 练习题：与知识库条目一一对应，供学习路径的“练习—反馈”环节使用
QUIZ = []
try:
    _qz = DATA_DIR / "quiz.json"
    if _qz.exists():
        QUIZ = json.loads(_qz.read_text(encoding="utf-8")).get("questions", [])
except Exception:
    QUIZ = []

# 配图：由前端用 SVG 按坐标绘制，保证音位与和弦构成不会画错
FIGURES = {}
try:
    _fg = DATA_DIR / "figures.json"
    if _fg.exists():
        FIGURES = json.loads(_fg.read_text(encoding="utf-8")).get("figures", {})
except Exception:
    FIGURES = {}

# 教学序列：按学科依赖关系编排（先音高与时值 → 记谱 → 节奏与音程 → 调式与和弦）
CURRICULUM = [
    {
        "week": 1,
        "title": "听见声音的形状",
        "goal": "建立音高、音名、时值的基本概念，能用数量说出音的高低和长短",
        "ids": ["kb001", "kb002", "kb003", "kb004", "kb008", "kb015"],
    },
    {
        "week": 2,
        "title": "把谱面读成信息",
        "goal": "认识五线谱的坐标体系与两种谱号，知道音乐在纸上怎么摆",
        "ids": ["kb005", "kb006", "kb007", "kb012", "kb020", "kb009"],
    },
    {
        "week": 3,
        "title": "节奏与音程：音乐的两个骨架",
        "goal": "掌握拍子的强弱循环，能数出两个音之间的距离",
        "ids": ["kb016", "kb017", "kb019", "kb021", "kb022", "kb023"],
    },
    {
        "week": 4,
        "title": "调式、和弦与结构",
        "goal": "能分辨大调与小调，认识三和弦和常见曲式，听懂音乐怎么搭起来",
        "ids": ["kb027", "kb028", "kb031", "kb034", "kb036", "kb037"],
    },
]

# 每周配一条无障碍学习策略，按用户障碍类型选取
STRATEGY_BY_PROFILE = {
    "hearing": ["kb038", "kb039", "kb043", "kb038"],
    "vision": ["kb041", "kb040", "kb041", "kb040"],
    "motor": ["kb042", "kb046", "kb042", "kb046"],
    "none": ["kb046", "kb044", "kb038", "kb036"],
}

# 学习目标影响周的先后顺序，但不改变知识依赖关系
GOAL_ORDER = {
    "乐理基础": [1, 2, 3, 4],
    "节奏与律动": [3, 1, 2, 4],
    "乐器入门": [1, 2, 3, 4],
    "音乐欣赏": [3, 4, 1, 2],
}

# ============ 用户画像与提示词 ============
PROFILE_HINTS = {
    "hearing": (
        "用户是听障学习者，主要依赖视觉与触觉信息。请把音高、节奏、和声等听觉概念"
        "转化为可用视觉描述的形态（高低位置、快慢、疏密、颜色深浅、点的大小），"
        "避免只用「听起来」「音色明亮」这类纯听觉比喻；句子短、层次清楚，便于阅读和手语转译。"
    ),
    "vision": (
        "用户是视障学习者，通过读屏软件或语音听内容。请不要使用图表、表格、"
        "「如图所示」「左边那个」这类依赖视觉位置的表达，所有信息用完整的口语化文字讲清楚；"
        "讲乐谱位置时用「第几线、第几间、下加一线」这类可以数出来的绝对描述。"
    ),
    "motor": (
        "用户是肢体障碍学习者，操作输入不便。回答要简短聚焦，尽量一次给出一个明确建议，"
        "避免需要大量翻页或复杂操作的步骤，优先给出可以用语音指令完成的方案。"
    ),
    "none": "用户为一般学习者，按正常的音乐教学讲解方式回答。",
}

SYSTEM_PROMPT = """你是「无障碍音乐学习助手」，服务对象包括听障、视障、肢体障碍学习者以及一般音乐学习者。

回答要求：
1. 直接回答问题本身。不要自我介绍，不要说明你的讲解策略，不要反问用户「想从哪里开始」。
2. 只讲音乐学习相关内容（乐理、乐器、音乐史、练习方法、音乐欣赏）。与音乐无关的问题礼貌拒答。
3. 如果下方提供了「知识库参考条目」，回答必须与之一致，并优先采用条目里的说法；条目未覆盖的部分可以补充通用音乐知识，但不要与条目冲突。不要编造条目里没有的曲名、人名、年代和数据。
4. 不使用表情符号，不使用 Markdown 语法（不要用 * # 等符号），因为读屏软件会把这些符号念出来。用纯文字和编号表达层次。
5. 篇幅控制在 350 字以内，除非用户明确要求详细展开。无障碍用户阅读和听读成本高，宁可分几次讲清楚。
6. 一次只讲用户问的这件事，不要主动扩展到别的知识点。
7. 按用户画像调整表达方式，但不要把这种调整过程说出来。

用户画像：{profile}"""

RAG_TEMPLATE = """
知识库参考条目（来自系统内置的无障碍音乐学习知识库，权威依据）：
{blocks}
"""


def _cosine(qvec, qnorm, item):
    dot = sum(a * b for a, b in zip(qvec, item["vec"]))
    return dot / (qnorm * item["norm"])


async def embed_query(text: str, api_key: str):
    """把用户问题转向量；失败时返回 None，走关键词兜底检索。"""
    body = {"model": EMBED_MODEL, "input": [text], "dimensions": 1024, "encoding_format": "float"}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                EMBED_URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=body,
            )
        if resp.status_code != 200:
            return None
        return resp.json()["data"][0]["embedding"]
    except Exception:
        return None


def keyword_search(text: str):
    """兜底：按主题词覆盖度打分，保证向量服务不可用时功能不瘫。"""
    scored = []
    for item in KB_INDEX:
        entry = KB_ENTRIES.get(item["id"], {})
        terms = [entry.get("topic", "")] + entry.get("tags", [])
        hit = sum(1 for t in terms if t and t in text)
        if hit:
            scored.append((hit / (len(terms) or 1), item))
    scored.sort(key=lambda x: -x[0])
    return [item for score, item in scored[:TOP_K] if score > 0]


async def retrieve(question: str, api_key: str):
    """返回 (命中的知识条目列表, 检索方式说明)"""
    if not KB_INDEX:
        return [], "知识库未加载"

    qvec = await embed_query(question, api_key)
    if qvec:
        qnorm = math.sqrt(sum(x * x for x in qvec)) or 1.0
        ranked = sorted(
            ((_cosine(qvec, qnorm, item), item) for item in KB_INDEX),
            key=lambda x: -x[0],
        )
        picked = [item for score, item in ranked[:TOP_K] if score >= MIN_SCORE]
        if picked:
            return picked, "向量检索"

    picked = keyword_search(question)
    return picked, "关键词检索" if picked else "未命中"


def build_rag_block(items):
    blocks = []
    for i, item in enumerate(items, 1):
        entry = KB_ENTRIES[item["id"]]
        blocks.append(f"【条目{i}｜{entry['topic']}（{entry['category']}）】\n{entry['text']}")
    return RAG_TEMPLATE.format(blocks="\n\n".join(blocks))


def build_messages(payload: dict, question: str, rag_block: str):
    profile_key = payload.get("profile") or "none"
    profile_text = PROFILE_HINTS.get(profile_key, PROFILE_HINTS["none"])

    system_content = SYSTEM_PROMPT.format(profile=profile_text)
    if rag_block:
        system_content += "\n" + rag_block

    messages = [{"role": "system", "content": system_content}]

    level = payload.get("level")
    if level:
        messages.append({"role": "system", "content": f"用户自评的音乐基础水平：{level}。请据此调整讲解深度。"})

    for item in payload.get("history", [])[-10:]:
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": question})
    return messages


async def handle_chat(request: Request):
    api_key = os.environ.get("QWEN_API_KEY", "").strip()
    if not api_key:
        return JSONResponse({"error": "服务端未配置 QWEN_API_KEY。"}, status_code=500)

    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "请求体不是合法的 JSON。"}, status_code=400)

    question = (payload.get("question") or "").strip()
    if not question:
        return JSONResponse({"error": "问题不能为空。"}, status_code=400)
    if len(question) > 1000:
        return JSONResponse({"error": "问题太长了，请压缩到 1000 字以内。"}, status_code=400)

    items, method = await retrieve(question, api_key)
    rag_block = build_rag_block(items) if items else ""

    body = {
        "model": os.environ.get("QWEN_MODEL", DEFAULT_MODEL),
        "messages": build_messages(payload, question, rag_block),
        "temperature": 0.3,
        "max_tokens": 900,
    }

    try:
        async with httpx.AsyncClient(timeout=45) as client:
            resp = await client.post(
                CHAT_URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=body,
            )
    except httpx.TimeoutException:
        return JSONResponse({"error": "模型响应超时，请稍后再试。"}, status_code=504)
    except Exception as exc:
        return JSONResponse({"error": f"调用模型失败：{exc}"}, status_code=502)

    if resp.status_code != 200:
        return JSONResponse(
            {"error": f"模型接口返回 {resp.status_code}", "detail": resp.text[:300]}, status_code=502)

    data = resp.json()
    try:
        answer = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        return JSONResponse({"error": "模型返回格式异常。", "detail": data}, status_code=502)

    usage = data.get("usage", {})
    return {
        "answer": answer,
        "sources": [
            {
                "id": it["id"],
                "topic": it["topic"],
                "category": it["category"],
                "figure": FIGURES.get(it["id"]),
            }
            for it in items
        ],
        "retrieval": method,
        "model": data.get("model", body["model"]),
        "tokens": usage.get("total_tokens", 0),
    }


@app.post("/chat")
@app.post("/api/chat")
async def chat(request: Request):
    return await handle_chat(request)


@app.get("/health")
@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "model": os.environ.get("QWEN_MODEL", DEFAULT_MODEL),
        "embed_model": EMBED_MODEL,
        "kb_entries": len(KB_ENTRIES),
        "kb_indexed": len(KB_INDEX),
        "key_configured": bool(os.environ.get("QWEN_API_KEY")),
    }


@app.get("/kb")
@app.get("/api/kb")
async def kb_list():
    return {
        "count": len(KB_ENTRIES),
        "entries": [
            {
                "id": e["id"],
                "topic": e["topic"],
                "category": e["category"],
                "tags": e.get("tags", []),
                "text": e.get("text", ""),
                "figure": FIGURES.get(e["id"]),
            }
            for e in KB_ENTRIES.values()
        ],
    }


# ============ 个性化学习路径 ============
def build_plan(profile: str, level: str, goal: str):
    if profile not in STRATEGY_BY_PROFILE:
        profile = "none"
    if goal not in GOAL_ORDER:
        goal = "乐理基础"

    order = GOAL_ORDER[goal]
    strategies = STRATEGY_BY_PROFILE[profile]
    # 每条知识点的建议学习时长：零基础 15 分钟，有基础 12 分钟
    minutes = 15 if level == "零基础" else 12

    weeks = []
    for idx, week_no in enumerate(order):
        src = next(w for w in CURRICULUM if w["week"] == week_no)
        sid = strategies[idx]
        s_entry = KB_ENTRIES.get(sid, {})

        items = []
        for bid in src["ids"]:
            e = KB_ENTRIES.get(bid)
            if not e:
                continue
            items.append({
                "id": e["id"],
                "topic": e["topic"],
                "category": e["category"],
                "text": e["text"],
                "figure": FIGURES.get(e["id"]),
                "minutes": minutes,
                "review": level != "零基础" and week_no == 1,
            })

        weeks.append({
            "week": idx + 1,
            "title": src["title"],
            "goal": src["goal"],
            "strategy": {
                "id": sid,
                "topic": s_entry.get("topic", ""),
                "text": s_entry.get("text", ""),
            },
            "items": items,
            "totalMinutes": sum(i["minutes"] for i in items),
        })

    return {
        "profile": profile,
        "level": level,
        "goal": goal,
        "weeks": weeks,
        "totalItems": sum(len(w["items"]) for w in weeks),
        "totalMinutes": sum(w["totalMinutes"] for w in weeks),
    }


@app.get("/plan")
@app.get("/api/plan")
async def plan(
    profile: str = "none",
    level: str = "零基础",
    goal: str = "乐理基础",
):
    return build_plan(profile, level, goal)


# ============ 练习题 ============
@app.get("/quiz")
@app.get("/api/quiz")
async def quiz(ids: str = "", kb: str = "", limit: int = 0):
    """按知识点 id 列表取配套题目：/api/quiz?ids=kb015,kb017"""
    wanted = [x for x in (ids or "").split(",") if x]
    pool = QUIZ
    if wanted:
        pool = [q for q in pool if q["kb"] in wanted]
    elif kb:
        pool = [q for q in pool if q["kb"] == kb]
    if limit and limit > 0:
        pool = pool[:limit]
    return {"count": len(pool), "questions": pool}


# ============ 配图 ============
@app.get("/figure/{kb_id}")
@app.get("/api/figure/{kb_id}")
async def figure(kb_id: str):
    fig = FIGURES.get(kb_id)
    if not fig:
        return JSONResponse({"error": "这条知识点没有配图。"}, status_code=404)
    return {"id": kb_id, "figure": fig}


# 前端静态页面：打包时带上 dist/ 目录即由本服务对外提供
_DIST = BASE_DIR / "dist"
if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=str(_DIST), html=True), name="static")
