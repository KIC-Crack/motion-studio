# Voice Studio 配音与克隆接入指南

本 Skill 使用 **Voice Studio**（本地优先开源语音工作台，默认地址 `http://localhost:3900`）完成旁白合成、人声克隆与精准时长/帧数测算，并直接输出到 Remotion 项目的 `public/audio/vo/` 目录，实现在 Remotion Studio 里零配置实时带声播放。

---

## 一、接入方式（优先 MCP，无 MCP 自动降级 REST 脚本）

### 方式 A：通过 Voice Studio MCP（推荐）

当环境已配置 Voice Studio MCP（默认端点 `http://127.0.0.1:3900/mcp/`）时，直接调用其工具：

1. **查看可用音色与语言**：调用 `list_voices`、`list_languages`，确认目标音色 `profile_id`。
2. **声音克隆（如需自定义作者/品牌人声）**：
   - 准备 `5–15 秒` 干净单人干声（wav/mp3，无背景音乐与强混响）及对应逐字文本 `ref_text`。
   - 调用 `clone_voice(name, ref_audio, ref_text, language, instruct?)` 获取持久化 `profile_id`。
3. **按段落/分镜逐句生成旁白**：
   - 调用 `generate_speech(text, voice=profile_id, ...)`，将生成的音频保存到 Remotion 项目的 `public/audio/vo/`（如 `public/audio/vo/s01_hook.wav`）。
   - 建议在服务端设置 `OMNIVOICE_MCP_OUTPUT_MODE=files`，直接返回本地文件路径以节省上下文 token。

### 方式 B：通过本地 REST API 脚本（OpenAI 兼容接口）

Voice Studio 默认在 `http://localhost:3900` 提供 OpenAI 兼容的 `/v1/audio/speech` 接口。运行配套脚本（传入目标视频 `--fps`，自动产出帧数清单）：

```bash
python scripts/voice_studio_tts.py \
  --script audio/vo_script.json \
  --out-dir public/audio/vo \
  --fps 30 \
  --base-url http://localhost:3900 \
  --model k2-fsa/OmniVoice \
  --voice <profile_id>
```

可用环境变量覆盖默认参数：`VOICE_STUDIO_URL`（默认 `http://localhost:3900`）、`VOICE_STUDIO_API_KEY`（默认 `local`）、`VOICE_STUDIO_MODEL`（默认 `k2-fsa/OmniVoice`）。

---

## 二、按分支定制 Voice Studio 语气与节奏

不同内容类型绝不能用同一种“播音腔”念稿，建议在 `vo_script.json` 的单句 `extra`（如 `instruct` / `style` / 标点停顿）中贴合分支与 Grill Me 敲定的作者底色：

| 分支 | 推荐人声气质与断句策略 |
| :--- | :--- |
| **`product-launch`（商业短片）** | 干脆、自信、语速偏快、句式极短，重音清晰便于贴合 BPM 节拍 |
| **`knowledge-essay`（知识/思想）** | 像一位思路极清、有个人态度的作者在面对面聊天——逻辑转折处稍作停顿，关键洞见放慢加重，允许带克制的幽默、反问或锋芒 |
| **`storytelling`（故事讲述）** | 像深夜讲故事的人——注重呼吸感、轻重缓急与情绪弧线，高潮或转折前刻意留白断句，绝不平铺直叙念新闻稿 |

---

## 三、旁白脚本格式（`audio/vo_script.json`）

```json
{
  "voice": "author-voice",
  "model": "k2-fsa/OmniVoice",
  "response_format": "wav",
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

## 四、真实时长与帧数反哺 Remotion 时间轴

`scripts/voice_studio_tts.py` 会用 `ffprobe` 自动测量每句真实时长，并在 `public/audio/vo/vo_manifest.json` 输出：
- `duration_sec` / `duration_frames`
- `suggested_start_sec` / `suggested_start_frame`、`suggested_end_sec` / `suggested_end_frame`
- `static_file_path`（如 `"audio/vo/s01_hook.wav"`，可直接传入 Remotion 的 `staticFile(...)`）

**对齐规则**：
- **商业短片**：核对每镜节拍帧数 `>= duration_frames + Math.round(0.25 * fps)`；
- **知识/故事片**：直接以 `suggested_start_frame` 和 `duration_frames` 排布 Remotion `<Sequence>`，每句独立成轨，方便后续在 Remotion Studio 里微调停顿。
- 若本机暂未启动 Voice Studio（`--health-only` 失败），提示用户启动服务，或让用户将现成音频放入 `public/audio/vo/` 继续流程。
