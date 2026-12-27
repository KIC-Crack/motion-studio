# 声音设计与时间轴节奏规范（Sound & Timing Modes — Remotion 原生轨）

声音与时间轴的组织方式取决于所选分支：**商业短片由 BPM 节拍主导**，而**知识思想与故事讲述由旁白语流与情绪起伏主导**。

使用 Remotion 后，所有旁白（VO）、背景音乐（BGM）、音效（SFX）和环境音**直接以 `<Audio>` 轨道排布在 Remotion 时间轴上**，在 Remotion Studio 里即可实时带声预览、随时拖拽对齐，无需在迭代期间反复手动用 FFmpeg 混音。草稿期可用 `edge-tts` 秒出音轨验证节奏，定稿后一键覆写同名 `.mp3` 升级为云端高质量旁白。

---

## 模式一：BPM 节拍驱动（适用于 `product-launch`）

给定音乐速度 `BPM`（示例：`120 BPM`，4/4 拍，`fps = 30` 或 `60`）：
- 单拍秒数：`beatSec = 60 / BPM`（120 BPM = `0.5s`）
- 单拍帧数：`beatFrames = Math.round((60 / BPM) * fps)`（30fps 时 = `15` 帧；60fps 时 = `30` 帧）
- 每个核心镜头 `<Sequence>`、转场点与重音 SFX 的 `from` 严格对齐整拍或半拍重音；节奏上采用“快切 2–3 镜（2–4 拍）+ 慢展 1 镜（6–8 拍）”制造张力。

---

## 模式二：语流与情绪驱动（适用于 `knowledge-essay` & `storytelling`）

讲故事和传达思想时，改用 **Narration-First（语流优先）** 时间轴：

1. **先出草稿旁白，再定 Remotion 帧轴**
   - `scripts/tts_generate.py --mode draft --fps 30` 会并发在 2–4 秒内将草稿音频写入 `public/audio/vo/*.mp3` 并生成 `vo_manifest.json`（含每句精确 `duration_sec`、`duration_frames`、`suggested_start_frame`、`pause_after_sec`）。
   - 在 Remotion 中把每条旁白作为独立 `<Sequence from={...} durationInFrames={...}>` 包裹 `<Audio src={staticFile('audio/vo/s01.mp3')} />`，用户在 Studio 时间轴里可以直接拖拉微调每句话的前后气口；全片定稿后再跑 `--mode final` 原地覆盖同名文件升级终版！
2. **尊重“留白”与“静默”的叙事力量**
   - **知识/思想片**：复杂图示成型或核心金句落地后，预留 `0.6–1.5s` 的微动消化窗；
   - **故事片**：关键转折或冲击瞬间，敢于安排 `1.0–2.5s` 慢镜推近 + 通过 `<Audio volume={(f) => ...} />` 把 BGM 短暂压低或抽空（Silence），制造远胜密集画面的张力。
3. **BGM 随情绪/论证段落动态推演**
   - 开头克制铺垫 → 展开段平稳托底 → 核心洞见/剧情转折处推起（Swell）或突然抽空 → 结尾自然淡出留余韵。

---

## 模式三：AI 视频原生声画与混合轨（适用于 `ai-video`）

新一代全模态视频生成模型（如 **MiniMax H3**）会输出带原生 32kHz 立体声（对白 + 环境音 + 动作音效）的 `.mp4`。在 Remotion 中通过 `@remotion/media` 的 `<Video>` 精准控制声画平衡，**严禁原生对白与外部旁白撞车**：
- **全原生声画**：保留 `<Video volume={1.0} />`，BGM 压低至 `0.12–0.22` 做情绪托底，转场处用短音频淡入淡出消除切点底噪跳变；
- **外部旁白主导**：对 `<Video muted />` 或设 `volume={0.10–0.18}` 仅留微弱环境氛围，由 `public/audio/vo/*.mp3` 承担主叙事；
- **混合交替**：在 `clips_manifest.json` 标记每镜 `audio_mode`（`native` / `muted` / `ambient`），按镜头切换人声主导权。

---

## Remotion 多轨音频编排参考（`@remotion/media`）

所有音频文件置于项目 `public/audio/` 下，用 `staticFile()` 引用（高级裁剪、淡入淡出、倍速见 `remotion-markup` 的 `audio.md` 与 `sfx.md`）：

| 音轨层 | 存放路径 | Remotion 音量 / 处理建议 | 各分支侧重 |
| :--- | :--- | :--- | :--- |
| **1. 旁白（VO）** | `public/audio/vo/*.mp3` | `volume={1.0}`（基准主轨），每段独立 `<Sequence>` 便于 Studio 拖动，草稿/终版同名无缝替换 | 商业片精炼干脆；知识/故事片为核心主轴，保留气口与语气 |
| **2. 背景音乐（BGM）** | `public/audio/bgm.*` | 无人声 `0.35–0.5`；有人声时用 `volume` 函数平滑压低（Ducking）至 `0.12–0.22`，尾段 `1–1.5s` 淡出 | 商业片强节奏驱动；知识片低干扰垫乐；故事片随情绪起伏推拉 |
| **3. 音效（SFX）** | `public/audio/sfx/*` | `volume={0.35–0.6}`，宁缺毋滥，单条独立 `<Sequence>` 对准触发帧 | 商业片高频强化 Hero Move；知识/故事片极度克制，只给顿悟或转折 |
| **4. 氛围环境音（Ambience，可选）** | `public/audio/ambience.*` | `volume={0.05–0.12}` 极轻铺底，不可浑浊人声 | 仅故事讲述分支按场景选用，拉满沉浸感 |

*(导出最终 MP4 时，Remotion 会自动将所有 `<Audio>` 音轨混音封装进 `out/video.mp4`，无需额外手动 FFmpeg 合成。)*
