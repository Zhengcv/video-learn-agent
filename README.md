# Video Learn Agent

把 B站/YouTube 教育/家教/教培/创业类视频，自动提炼成「经验卡片」的本地网页工具。

## 这是什么

一个给家教平台创业者的**个人学习工具**。粘贴视频链接 → AI 自动看完字幕 → 提炼成五字段「经验卡片」→ 本地网页浏览。

**不是**视频摘要工具。核心输出是「你学到了什么、明天能做什么」，不是「这视频讲了什么」。

设计冻结文档：`d:/llm/teacher/docs/research/07-video-summary-agent/design.md`

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 启动网页
python -m video_learn_agent.cli serve
# → 打开 http://127.0.0.1:8000

# 或命令行处理一个视频
python -m video_learn_agent.cli process "https://www.bilibili.com/video/BV1xx..."

# 或手动粘贴转录文本 (无 URL 模式)
python -m video_learn_agent.cli paste "pasted transcript text..."
```

## LLM API Key

经验卡片生成需要 LLM API。设置环境变量：

```bash
# 默认 Claude
export VLA_CLAUDE_API_KEY="sk-ant-..."
export VLA_LLM_MODEL="claude-sonnet-4-20250514"

# 或切换到 GPT
export VLA_LLM_PROVIDER="openai"
export VLA_OPENAI_API_KEY="sk-..."
export VLA_OPENAI_MODEL="gpt-4o-mini"
```

## 架构

```
URL 输入 → 平台识别 → 三层字幕回退 → 转录后处理 → LLM 经验卡片 → 本地 JSON 存储 + 网页浏览
                     (API → yt-dlp → Whisper)           (五字段)
```

分层：
- `video_learn_agent/extractor/` — 平台识别、B站/YT 字幕提取（三层回退）、转录后处理、手动粘贴
- `video_learn_agent/llm/` — 经验卡片提示词 + Claude/GPT API 调用
- `video_learn_agent/storage/` — 卡片 JSON 落盘 + index.json 索引 + URL 缓存 + 跨视频矛盾检测
- `video_learn_agent/web/` — FastAPI 网页（Jinja2 模板 + vanilla JS）
- `video_learn_agent/cli.py` — 命令行入口
- `video_learn_agent/schemas.py` — 数据契约（所有层共享）· **不可修改**

## 经验卡片 Schema（五字段）

```json
{
  "counterintuitive": [{"claim": "...", "context": "...", "timestamp": "12:34"}],
  "key_numbers": [{"number": "73%", "meaning": "准时率是续课第一因素"}],
  "failure_cases": [{"who": "...", "action": "...", "result": "...", "lesson": "..."}],
  "executable_actions": ["明天加一个兴趣类入口"],
  "cross_video_contradictions": []
}
```

## 存储结构

```
experience-cards/
  index.json                # 全量索引 (列表/搜索)
  2026-08-18/
    bilibili-BV1xxx.json    # 单卡 JSON
cache/
  cache.json                # URL → card_id 映射 (TTL 7天)
```

## 技术栈

- Python 3.10+ / FastAPI / Uvicorn / Pydantic v2
- Jinja2 服务端渲染（零前端构建步骤）+ vanilla JS
- httpx (LLM 调用 + TestClient)
- bilibili-api-python / youtube-transcript-api / yt-dlp（字幕提取）
- 数据库：无。纯文件系统（JSON + 索引）——遵循「素材库轻量化」原则

## 不当做（阶段三再说）

- MCP 服务器 / 搜索服务
- 向量数据库 / embedding / RAG
- 用户系统 / 登录 / 多用户 / 云部署
- Whisper 本地 ASR（可选，`VLA_ALLOW_WHISPER=1` 启用 Layer 3）
- 多平台（抖音/快手/小红书）

## 目录契约

- `schemas.py` 是唯一跨层契约，**变量名/字段不可改**。改它 = 改全项目。
- 车道间通信只通过 schemas 中的模型（`TranscriptResult` / `ExperienceCard` / `CardIndexEntry`）