"""
基于大模型的无障碍音乐学习辅助系统 —— 后端服务

部署形态：Vercel Python Serverless Function
对外路由：/api/chat  （Vercel 会把 api/index.py 挂载到 /api 前缀，
                      所以为了本地调试和线上都能用，下面同时注册了带/不带前缀两套路由）

环境变量（Vercel 控制台里配置）：
    QWEN_API_KEY   阿里云百炼 API Key（必填）
    QWEN_MODEL     模型名，默认 qwen3.8-flash（可选 qwen-plus 质量更好）
"""

import os

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# 本地开发时从 .env 读取环境变量（线上 Vercel 用控制台配置，不会走这里）
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

DASHSCOPE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("QWEN_MODEL", "qwen3.8-flash")

app = FastAPI(title="无障碍音乐学习辅助系统 API", version="0.1.0")

# 前端与后端同域部署时其实不需要 CORS，这里放开是为了本地前后端分端口调试方便
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 三类用户的表达策略，后续会并进 RAG 检索结果一起注入
PROFILE_HINTS = {
    "hearing": (
        "用户是听障学习者，主要依赖视觉信息。请把音高、节奏、和声等听觉概念"
        "转化为可用视觉想象描述的形态（高低、快慢、疏密、颜色深浅、图形走势），"
        "避免只用“听起来”“音色明亮”这类纯听觉比喻；句子短、层次清楚，便于阅读和手语转译。"
    ),
    "vision": (
        "用户是视障学习者，通过读屏软件或语音听内容。请不要使用图表、表格、"
        "“如图所示”“左边那个”这类依赖视觉位置的表达，所有信息用完整的口语化文字讲清楚；"
        "讲乐谱位置时用“第几线、第几间”这类可听懂的绝对描述。"
    ),
    "motor": (
        "用户是肢体障碍学习者，操作输入不便。回答要简短聚焦，尽量一次给出一个明确建议，"
        "避免需要大量翻页或复杂操作的步骤，优先给出可以用语音指令完成的方案。"
    ),
    "none": "用户为一般学习者，按正常的音乐教学讲解方式回答。",
}

SYSTEM_PROMPT = """你是“无障碍音乐学习助手”，服务对象包括听障、视障、肢体障碍学习者以及一般音乐学习者。

回答要求：
1. 直接回答问题本身。不要自我介绍，不要说明你的讲解策略，不要反问用户“想从哪里开始”，除非用户的问题确实缺少关键信息无法回答。
2. 只讲音乐学习相关内容（乐理、乐器、音乐史、练习方法、音乐欣赏）。与音乐无关的问题礼貌拒答，并引导回音乐学习。
3. 讲解由浅入深：先给一句结论，再展开说明，必要时给一个具体例子。
4. 内容要准确。不确定的知识点要明确说明“这一点我不确定”，不要编造人名、曲名、年代和数据。
5. 不使用表情符号，不使用 Markdown 语法（不要用 * # 等符号做强调或标题），因为读屏软件会把这些符号念出来。用纯文字和编号来表达层次。
6. 篇幅控制在 350 字以内，除非用户明确要求详细展开。无障碍用户阅读和听读成本高，宁可分几次讲清楚，也不要一次堆太多内容。
7. 一次只回答用户问的这一件事，不要主动扩展到其他知识点。
8. 用户侧重哪种感知通道，就直接用对应的方式讲出来（见下方的用户画像说明），不要把这种调整过程说出来。

用户画像：{profile}"""


def _build_messages(payload: dict, question: str) -> list:
    """把前端传来的对话历史拼成 DashScope 需要的格式，末尾接上当前问题。"""
    profile_key = payload.get("profile") or "none"
    profile_text = PROFILE_HINTS.get(profile_key, PROFILE_HINTS["none"])
    messages = [{"role": "system", "content": SYSTEM_PROMPT.format(profile=profile_text)}]

    level = payload.get("level")
    if level:
        messages.append(
            {"role": "system", "content": f"用户自评的音乐基础水平：{level}。请据此调整讲解深度。"}
        )

    for item in payload.get("history", [])[-10:]:  # 只带最近 10 轮，控制 token 消耗
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})

    # 关键：把用户这次的问题接在最后
    messages.append({"role": "user", "content": question})

    return messages


async def _handle_chat(request: Request):
    api_key = os.environ.get("QWEN_API_KEY", "").strip()
    if not api_key:
        return JSONResponse(
            {"error": "服务端未配置 QWEN_API_KEY，请检查环境变量。"}, status_code=500
        )

    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "请求体不是合法的 JSON。"}, status_code=400)

    question = (payload.get("question") or "").strip()
    if not question:
        return JSONResponse({"error": "问题不能为空。"}, status_code=400)
    if len(question) > 1000:
        return JSONResponse({"error": "问题太长了，请压缩到 1000 字以内。"}, status_code=400)

    body = {
        "model": os.environ.get("QWEN_MODEL", DEFAULT_MODEL),
        "messages": _build_messages(payload, question),
        "temperature": 0.3,      # 教学场景要稳，不要发散
        "max_tokens": 900,       # 控制单次回答长度，也控制响应时间
    }

    try:
        async with httpx.AsyncClient(timeout=45) as client:
            resp = await client.post(
                DASHSCOPE_URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=body,
            )
    except httpx.TimeoutException:
        return JSONResponse({"error": "模型响应超时，请稍后再试。"}, status_code=504)
    except Exception as exc:  # 网络类异常
        return JSONResponse({"error": f"调用模型失败：{exc}"}, status_code=502)

    if resp.status_code != 200:
        detail = resp.text[:300]
        return JSONResponse(
            {"error": f"模型接口返回 {resp.status_code}", "detail": detail}, status_code=502
        )

    data = resp.json()
    try:
        answer = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        return JSONResponse({"error": "模型返回格式异常。", "detail": data}, status_code=502)

    usage = data.get("usage", {})
    return {
        "answer": answer,
        "model": data.get("model", body["model"]),
        "tokens": usage.get("total_tokens", 0),
    }


# 线上：Vercel 把 api/index.py 挂在 /api 下，实际路径会是 /chat
# 本地：uvicorn 直接跑，路径是 /api/chat
# 两种都注册，省得来回改
@app.post("/chat")
@app.post("/api/chat")
async def chat(request: Request):
    return await _handle_chat(request)


@app.get("/health")
@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "model": os.environ.get("QWEN_MODEL", DEFAULT_MODEL),
        "key_configured": bool(os.environ.get("QWEN_API_KEY")),
    }
