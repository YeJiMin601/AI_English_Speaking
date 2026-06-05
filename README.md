# AI 英语口语陪练 (English Speaking Coach)

赛题一：场景化 AI 英语口语练习工具。当前含 **PR3 场景化 LLM 多轮对话**。

## 功能状态

| 功能 | 状态 |
|------|------|
| 一键启动（FastAPI + 静态页） | ✅ |
| 健康检查 `/api/health` | ✅ |
| 场景列表 `/api/scenarios` | ✅ |
| 开始/结束会话 | ✅ |
| 按住录音 → `POST /api/dialogue` → 英文转写 | ✅ PR2 |
| 用户气泡「回放」本地录音 | ✅ |
| MOCK ASR（无需 API Key） | ✅ 默认开启 |
| 通义千问 Qwen3-ASR-Flash | ✅ `ASR_PROVIDER=qwen` + 百炼 API Key |
| 其他 Whisper 兼容 ASR | ✅ `ASR_PROVIDER=whisper` |
| 场景化 LLM 英语回复（通义 qwen-plus / MOCK） | ✅ PR3 |
| TTS / 纠错 / 课后总结 | 🔜 PR4+ |

## 环境要求

- Python 3.11+
- Windows：PowerShell 执行 `run.ps1`；macOS/Linux：`bash run.sh`

## 快速开始

```powershell
cd "d:\CURSOR\code by crusor\AI_English"
.\run.ps1
```

浏览器打开：**http://127.0.0.1:8000**

- 首页：选择场景 → 开始练习 → **按住说话** → 松开后查看英文转写（MOCK 模式按场景返回示例句）
- API 文档：http://127.0.0.1:8000/docs

### PR2 测试方式

1. `.\run.ps1` 启动后，选「Ordering Food」并开始练习。
2. 按住「按住说话」约 1 秒再松开。
3. 聊天气泡应出现含 `latte` 的英文句子，并标注「MOCK 识别」。
4. 点击气泡上的 **「▶ 回放」**，应听到刚才录制的原声（与 MOCK 文字无关）。
5. 终端执行 `pytest`，应包含 `test_dialogue.py` 用例。

### 配置

复制环境变量模板并按需填写（脚手架默认 `MOCK_MODE=true`，无需密钥即可运行）：

```powershell
copy .env.example .env
```

## 通义千问语音识别配置（推荐）

项目已接入 **阿里云百炼 · 通义千问 Qwen3-ASR-Flash**，将浏览器录音 Base64 上传至 DashScope 进行听写。PR3 的对话 LLM 也可复用同一百炼 API Key。

### 第一步：注册百炼并创建 API Key

1. 打开 [阿里云百炼控制台](https://bailian.console.aliyun.com)（需阿里云账号）。
2. 按指引开通 Model Studio / 百炼服务。
3. 进入 **API-KEY 管理** → 创建 Key，复制（形如 `sk-...`）。
4. 确认账户有免费额度或余额（以控制台为准）。

文档：[获取 API Key](https://help.aliyun.com/zh/model-studio/get-api-key)、[Qwen-ASR 说明](https://help.aliyun.com/zh/model-studio/qwen-asr-api-reference)

### 第二步：编辑项目根目录的 `.env`

```env
MOCK_MODE=false

ASR_API_KEY=sk-你的百炼密钥
ASR_PROVIDER=qwen
ASR_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
ASR_MODEL=qwen3-asr-flash
```

> `.env` 不要提交到 GitHub（已在 `.gitignore` 中）。

### 第三步：重启并验证

1. 终端 **Ctrl+C** 停止服务，再 `.\run.ps1`。
2. 浏览器 **Ctrl+F5** 刷新 http://127.0.0.1:8000
3. 开始练习 → 按住说话说英语（如 *Hello, nice to meet you*）→ 松开。
4. 成功标志：
   - 气泡标注 **（通义千问 ASR）**
   - 文字接近你刚说的内容
   - **回放** 仍可听原声

### 其他 ASR 服务（Whisper 兼容）

```env
ASR_PROVIDER=whisper
ASR_API_KEY=sk-...
ASR_BASE_URL=https://api.siliconflow.cn/v1
```

### 常见问题

| 现象 | 处理 |
|------|------|
| 仍显示「MOCK 识别」 | `MOCK_MODE=false`、`ASR_API_KEY` 已填、已重启 |
| `ASR provider error` / 502 | Key 错误、无余额、地域 URL 不对（国内用 `dashscope.aliyuncs.com`） |
| 识别结果为空 | 录音太短；靠近麦克风；检查浏览器是否允许麦克风 |
| 识别很慢 | 通义云端首次调用可能数秒，属正常 |

### PR3 LLM 对话配置

`POST /api/dialogue` 在 ASR 后会调用 LLM 生成场景内英语回复。配置示例：

```env
LLM_API_KEY=          # 可留空，自动复用 ASR_API_KEY
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-plus
```

验证：开始练习 → 按住说话 → 应出现 **用户转写 + AI 英语回复**（标注「通义千问」或「MOCK 回复」）。

**说明**：通义 ASR 与 LLM 可共用同一百炼 Key。

## 开发

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
```

## 项目结构

```text
backend/app/     # FastAPI 与业务逻辑
frontend/        # 静态页面（由 Python 同一端口托管）
tests/           # 冒烟测试
docs/            # 架构说明
```

## Demo 视频

（提交后在此附上链接）

## License

MIT（可按赛题要求调整）
