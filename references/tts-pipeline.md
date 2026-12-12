# 两档极速配音管线（Draft `edge-tts` → Final 云端 TTS / 本地可选）

为彻底解决本地语音大模型推理慢的问题，本 Skill 采用**“草稿秒出 + 定稿一键替换 + 增量缓存并发”**的两档配音架构，由统一脚本 `scripts/tts_generate.py` 驱动，并直接输出到 Remotion 的 `public/audio/vo/` 目录。

---

## 一、两档策略：为什么快 10 倍？

| 档位 | 命令参数 | 默认引擎 | 耗时（20 句） | 作用 |
| :--- | :--- | :--- | :---: | :--- |
| **草稿档（Draft）** | `--mode draft` | **`edge`**（免费 `edge-tts`） | **2–4 秒** | 零 Key、零 GPU；在 Phase 4 秒出整片旁白铺进 Remotion Studio，专注改文案、调分镜与镜头节奏 |
| **终版档（Final）** | `--mode final --provider <...>` | **`minimax`** / **`doubao`** / **`qwen`**（兼容 `voicestudio` / `openai-compat`） | **3–8 秒**（云端并发） | 全片文案与镜头定稿后，一键覆写 `public/audio/vo/<id>.mp3` 同名文件，Remotion 代码零路径改动（只需按新 `vo_manifest.json` 微调少量帧长） |

**内置双提速机制**：
1. **SHA-256 增量缓存**：`vo_manifest.json` 记录每句 `provider + model + voice + text + extra` 的哈希；只改第 5 句台词重跑时，其余未改句子直接 `CACHE HIT` 0 秒跳过（需强制重跑加 `--force`）。
2. **多线程并发**：`edge` 与云端 API 默认 6 路并发（`--workers` 可调），整片耗时约等于最长单句的耗时。

---

## 二、快速上手命令

### 1. 环境自检
```bash
# 检查草稿引擎（未装则运行 pip install edge-tts）
python scripts/tts_generate.py --mode draft --health-only

# 检查终版云端引擎（任选一家）
python scripts/tts_generate.py --mode final --provider minimax --health-only
python scripts/tts_generate.py --mode final --provider doubao --health-only
python scripts/tts_generate.py --mode final --provider qwen --health-only
```

### 2. 草稿期秒出整片（Phase 4 默认执行）
```bash
python scripts/tts_generate.py \
  --mode draft \
  --script audio/vo_script.json \
  --out-dir public/audio/vo \
  --fps 30
```

### 3. 定稿后一键升级终版（Phase 7 导出前执行）
```bash
# 任选一家已配置 Key 的云端服务（也可传 --provider voicestudio 回退本地克隆）
python scripts/tts_generate.py \
  --mode final \
  --provider minimax \
  --script audio/vo_script.json \
  --out-dir public/audio/vo \
  --fps 30
```

---

## 三、各 Provider 环境变量与推荐配置

| Provider | 所需环境变量 | 默认模型 / 端点 | 优势场景 |
| :--- | :--- | :--- | :--- |
| **`edge`**（草稿默认） | 无需 Key（仅需 `pip install edge-tts`） | 微软神经语音（默认 `zh-CN-YunxiNeural`） | 免费极速草稿轨、节奏验证 |
| **`minimax`** | `MINIMAX_API_KEY`（可选 `MINIMAX_BASE_URL`、`MINIMAX_GROUP_ID`） | `speech-02-turbo` / `speech-02-hd`（`https://api.minimaxi.com/v1/t2a_v2`，国际站改 `https://api.minimax.io`） | 中英混排、情绪自然、支持快速克隆 |
| **`doubao`**（火山引擎） | `DOUBAO_APP_ID`、`DOUBAO_ACCESS_TOKEN`（可选 `DOUBAO_CLUSTER`，克隆音色用 `volcano_icl`） | `https://openspeech.bytedance.com/api/v1/tts` | 中文口语感、故事叙述与拟人度极强 |
| **`qwen`**（阿里云百炼） | `DASHSCOPE_API_KEY`（可选 `DASHSCOPE_BASE_URL`） | `qwen3-tts-flash` / `qwen3-tts-instruct-flash` | 中英原生、低延迟、支持 `instructions` 语气控制 |
| **`voicestudio`**（可选本地） | 无需 Key（可选 `VOICE_STUDIO_URL`，默认 `http://localhost:3900`） | 本地 OpenAI 兼容 `/v1/audio/speech`（亦支持 Voice Studio MCP） | 离线本地人声克隆（需开启 CUDA GPU，否则推理较慢） |
| **`openai-compat`** | `OPENAI_API_KEY`、`OPENAI_TTS_BASE_URL` | `gpt-4o-mini-tts` | 任意 OpenAI `/v1/audio/speech` 兼容网关 |

> 可设置全局环境变量 `MOTION_STUDIO_FINAL_TTS_PROVIDER`（如 `minimax` / `doubao` / `qwen`），以后跑 `--mode final` 无需重复传 `--provider`。

---

## 四、旁白脚本格式（`audio/vo_script.json` — 草稿与终版配置分离）

推荐同时声明 `draft` 和 `final` 区块，确保两个档位互不串音色参数，且统一输出 `.mp3` 实现无缝替换：

```json
{
  "response_format": "mp3",
  "draft_provider": "edge",
  "final_provider": "minimax",
  "draft": {
    "voice": "zh-CN-YunxiNeural",
    "extra": { "rate": "+0%" }
  },
  "final": {
    "model": "speech-02-hd",
    "voice": "male-qn-jingying",
    "extra": { "speed": 1.0 }
  },
  "lines": [
    {
      "id": "s01_hook",
      "beat_start": 0,
      "pause_after_sec": 0.6,
      "text": "我们总以为，效率越高，人就越自由。"
    },
    {
      "id": "s02_turn",
      "pause_after_sec": 1.0,
      "text": "但如果你把时间拉长到十年，会发现恰恰相反。"
    }
  ]
}
```

---

## 五、按分支定制人声气质与真实帧数回填

| 分支 | 推荐人声气质与断句策略 |
| :--- | :--- |
| **`product-launch`（商业短片）** | 干脆、自信、语速偏快、句式极短，重音清晰便于贴合 BPM 节拍 |
| **`knowledge-essay`（知识/思想）** | 思路极清、有个人态度的作者面对面交谈——逻辑转折留停顿，关键洞见放慢加重 |
| **`storytelling`（故事讲述）** | 注重呼吸感、轻重缓急与情绪弧线，高潮或转折前刻意留白断句，绝不平铺直叙念播音稿 |

脚本执行后会自动在 `public/audio/vo/vo_manifest.json` 写入每句精确的 `duration_sec`、`duration_frames`、`suggested_start_frame`、`suggested_end_frame` 与 `static_file_path`（如 `"audio/vo/s01_hook.mp3"`），直接用于 Remotion `<Sequence>` 排布。
