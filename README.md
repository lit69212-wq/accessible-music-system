# 基于大模型的无障碍音乐学习辅助系统

面向听障、视障、肢体障碍学习者的网页版音乐学习辅助系统。用户通过浏览器直接访问，无需安装任何客户端。

微专业毕业设计项目 · 北京联合大学特殊教育学院

## 当前进度

已完成（可运行的最小闭环）：

- 前端页面：对话界面、障碍类型选择、音乐基础选择
- 无障碍功能：跳过导航链接、键盘操作（Ctrl+Enter 发送）、高对比度模式、大字号模式、语音朗读（浏览器 Web Speech API）、读屏软件播报（aria-live / role=alert）
- 后端接口：FastAPI 封装通义千问，按用户障碍类型调整讲解方式
- 部署配置：Vercel 一体化部署（前端静态 + Python 函数）

待开发：

- RAG 音乐知识库检索增强（提高乐理知识准确性、抑制幻觉）
- 个性化学习路径（评估—规划—练习—反馈闭环）
- 学习进度记录
- 图像输出：节奏示意图、和弦图解（概念验证）
- 触觉反馈：Vibration API 节奏振动（概念验证，仅手机端）
- 用户测试与 SUS 量表

## 技术栈

| 层 | 选型 |
|---|---|
| 前端 | Vue 3 + Vite，原生 CSS（无 UI 框架，便于精确控制无障碍属性） |
| 后端 | Python FastAPI，部署为 Vercel Serverless Function |
| 大模型 | 通义千问（阿里云百炼，OpenAI 兼容接口），默认 qwen3.8-flash |
| 语音 | 浏览器 Web Speech API（零成本、无后端依赖） |
| 部署 | Vercel（前端静态托管 + Python 函数），同域部署无跨域问题 |

## 目录结构

```
accessible-music-system/
├── api/
│   └── index.py        后端 FastAPI 应用（对话、健康检查）
├── src/
│   ├── App.vue          主页面：对话 + 无障碍设置
│   ├── main.js          入口
│   └── style.css        全局样式与无障碍主题（高对比度/大字号/焦点框）
├── index.html
├── vite.config.js       本地开发把 /api 代理到 8000 端口
├── vercel.json          函数超时配置
├── requirements.txt     后端 Python 依赖
├── .env.example         环境变量模板
└── package.json
```

## 本地运行

需要 Python 3.10+ 与 Node.js 18+。

1. 安装依赖

```bash
python -m pip install -r requirements.txt
npm install
```

2. 配置 API Key：复制 `.env.example` 为 `.env`，填入百炼的 `QWEN_API_KEY`

3. 启动后端（一个终端）

```bash
python -m uvicorn api.index:app --reload --port 8000
```

4. 启动前端（另一个终端）

```bash
npm run dev
```

浏览器打开 http://localhost:5173

## 部署到 Vercel

1. 代码推到 GitHub
2. Vercel 导入该仓库，框架自动识别为 Vite
3. 在 Vercel 项目 Settings → Environment Variables 里添加 `QWEN_API_KEY`（**不要把 Key 写进代码或 .env 文件上传**）
4. 部署完成，拿到 `xxx.vercel.app` 网址

## 无障碍设计说明

对照 WCAG 2.2 已落实的部分：

- 1.3.1 信息与关系：语义化标签（header/main/section/article）、标题层级、表单 label 绑定
- 1.4.3 对比度：正文与背景对比度达 AA；高对比度模式为纯黑底黄字
- 2.1.1 键盘：全部功能可键盘操作，Ctrl+Enter 发送，:focus-visible 提供 4px 焦点框
- 2.4.1 绕过区块：页面顶部的“跳到主要内容”链接
- 4.1.3 状态消息：对话区 role="log" aria-live="polite"，错误提示 role="alert"
- 2.3.3 动画：遵循 prefers-reduced-motion

## 说明

系统回答由大模型生成，作为学习辅助参考，专业问题以教材和教师讲解为准。
