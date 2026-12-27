---
name: motion-studio
description: >-
  End-to-end video production harness powered by the Remotion skill suite
  (`remotion-best-practices`, `remotion-create`, `remotion-studio`, `remotion-interactivity`,
  `remotion-markup`, `remotion-render`) with four specialized creative branches:
  (1) Product Launch & Brand Motion Graphics, (2) Knowledge, Ideas & Video Essays,
  (3) Cinematic Narrative Storytelling (code/illustrative), and
  (4) AI Video Generation Films (e.g., MiniMax H3 / Hailuo 3, Kling, Veo, Seedance)
  assembled, color-graded, and titled in Remotion Studio. Features a mandatory pre-brief
  Grill Me creative interview, content-driven style derivation in the Director's Brief,
  two-stage fast TTS (edge-tts drafts + cloud final), headless 3D modeling via
  `wrong-nebula/sculta`, and a token-efficient holistic visual critique loop.
  当用户要求制作产品发布/品牌动效短片、知识科普/思想观点视频（Video Essay）、叙事故事动效视频，
  或使用视频生成模型（如 MiniMax H3 / Hailuo 3、可灵、Veo、Seedance 等）生成分镜并用 Remotion Studio 精剪包装出片时触发此 Skill。
---

# Motion Studio：四分支 Remotion 工程化视频生产工作流（Harness）

核心理念：
1. **内容决定路线与风格**：先选创作分支（代码动效 vs. AI 视频生成模型），在写导演简报和定风格之前先过 **Grill Me 前置拷问**，由内容本身生长出专属视觉风格；
2. **两档极速迭代（省时省钱）**：配音走草稿 **`edge-tts`**（2–4 秒）→ 终版云端一键升级；AI 视频模型分支走 **`768P` 草稿试拍** → 确认剪辑后再按需升 **`2K` 终版**（全流程内置 SHA-256 增量缓存）；
3. **Remotion Studio 统一精剪与微调**：无论是代码动效还是 MiniMax H3 等模型生成的实拍质感分镜，最终都汇总到 **Remotion Studio** 实时播放、拖拽切点、统一调色、加字幕/标题与秒级手改。

---

## 第一步：分支路由（Phase 0 — 必先判定，只读对应分支）

根据用户的创作目标与画面形态，先锁定唯一主分支（若目标模糊，在 Phase 3 Grill Me 一起敲定）：

| 分支 ID | 适用内容 | 画面生产方式与时间轴 | 视觉设定模板 | 必读指南（按需加载） |
| :--- | :--- | :--- | :--- | :--- |
| **`product-launch`** | 产品发布片、UI 展示、品牌宣传、高能商业短片（15–60s） | **代码动效 + BPM 节拍驱动** | [brand-spec.template.md](./resources/brand-spec.template.md) | [产品发布分支](./references/branches/product-launch.md) |
| **`knowledge-essay`** | 知识科普、技术/商业原理、思维模型、观点与思想表达 | **代码图示 + 旁白语流驱动** | [visual-world.template.md](./resources/visual-world.template.md) | [共用创作原则](./references/editorial-principles.md) + [知识思想分支](./references/branches/knowledge-essay.md) |
| **`storytelling`** | 人物/品牌故事、历史轶事、个人经历、寓言与情绪叙事短片 | **代码/插画电影感 + 语流情绪驱动** | [visual-world.template.md](./resources/visual-world.template.md) | [共用创作原则](./references/editorial-principles.md) + [故事讲述分支](./references/branches/storytelling.md) |
| **`ai-video`** | 实拍电影感、人物表演、自然光影/奇观大片、TVC 概念片（如 **MiniMax H3**） | **视频生成模型出分镜（768P→2K）+ Remotion Studio 精剪/调色/包装** | [visual-world.template.md](./resources/visual-world.template.md) + [shots-manifest.template.json](./resources/shots-manifest.template.json) | [共用创作原则](./references/editorial-principles.md) + [AI 视频生成分支](./references/branches/ai-video.md) |

> **混合模式提示**：前三个代码分支遇到少量需要实拍质感/复杂物理动态的镜头时，也可按需调用 `ai-video` 管线生成局部片段插入 Remotion 时间轴；反之 `ai-video` 分支的片头标题、字幕、数据浮层与结尾 Logo 定版统一用 Remotion `<Interactive.*>` 叠加，严禁让视频模型硬画复杂文字。

---

## 标准 Remotion 项目结构

```text
<project>/
├── brand-spec.md 或 visual-world.md  # 按分支选用：商业品牌规范 / 推导落地的视觉世界观
├── public/                           # Remotion 静态资产（staticFile() 读取，Studio 实时播放）
│   ├── assets/                       # Logo、UI 截图、配图、Sculta 蓝图 SVG / 3D 静帧、本地字体
│   ├── refs/                         # ai-video 角色/场景/道具一致性参考图（@Image1 等）
│   ├── clips/                        # ai-video 生成或导入的分镜 .mp4 + clips_manifest.json
│   ├── models/                       # 可选：Sculta 导出的水密 .glb 3D 模型（供 <ThreeCanvas> 加载）
│   └── audio/
│       ├── vo/                       # 逐句旁白 .mp3（草稿/终版同名无缝替换）+ vo_manifest.json
│       ├── bgm.*                     # 背景音乐
│       └── sfx/                      # 音效与环境音
├── video/
│   └── shots_manifest.json           # ai-video 分镜提示词、参考锚点与 768P/2K 配置
├── models/                           # 可选：Sculta-Pipe 3D 源码（*.sculta）
├── audio/
│   └── vo_script.json                # 分镜/分段旁白脚本（含 draft / final 音色配置）
├── refs/                             # 可选：参考视频
├── src/
│   ├── Root.tsx                      # 内联 Composition 元数据、defaultProps 与 Zod schema
│   ├── MainVideo.tsx                 # 总时间轴（音轨 + 多幕 Sequence / Video 精剪轨）
│   └── scenes/                       # 各幕独立组件（Interactive.* 可在 Studio 直接编辑）
├── build/
│   ├── ref_analysis/                 # 可选：参考片接触表与 style_grammar.md
│   ├── grill_alignment.md            # Grill Me 前置拷问对齐结论
│   ├── directors_brief.md            # 导演简报（内容五维风格推导 + 分镜 + 评审锚点）
│   ├── 3d_preview/                   # 可选：Sculta 四视图预检 PNG 与 sculta_manifest.json
│   ├── preview/                      # Remotion --frames 锚点帧与接触表
│   └── critique_round_*.md           # 作品级视觉评审记录
└── out/
    └── video.mp4                     # 用户明确要求导出后生成的最终成片
```

---

## 标准执行流程（Phase 1 → Phase 7）

**四条硬闸门**：
1. 严禁跳过 **Phase 3（Grill Me 拷问）** 直接拍脑袋定风格、生成导演简报或盲抽 AI 视频镜头（除非用户明确要求跳过）；
2. 严禁跳过 **Phase 5（导演简报）** 直接盲写 Remotion 代码或提交视频生成 API 任务；
3. 工程脚手架就绪后**尽早拉起 Remotion Studio**，默认按 `remotion-interactivity` / `video-editing` 编写可手调轨道，**绝不覆盖用户在 Studio 手调过的改动**；
4. 严禁跳过 **Phase 7（作品级视觉评审）**，且**仅在用户明确要求导出时再渲染完整 MP4**（平时优先交付 Remotion Studio 实时可编辑预览）。

### Phase 1：环境检查、立题与真实素材收集

1. 检查工具：`node` / `npx`、`ffmpeg`、`ffprobe`、`python`；按需检查配音或视频生成环境：
   ```bash
   python ./scripts/tts_generate.py --mode draft --health-only
   # 若走 ai-video 分支（MiniMax H3）：
   python ./scripts/video_gen.py --health-only
   ```
2. 通读通用工艺基线与 Remotion 协作指南：[Motion Studio Rules](./references/motion-studio-rules.md) + [Remotion 制作指南](./references/remotion-production.md)。
3. 梳理原始想法/文稿与已有真实素材：
   - `product-launch` → 复制 [brand-spec.template.md](./resources/brand-spec.template.md) 为 `brand-spec.md`；
   - `knowledge-essay` / `storytelling` / `ai-video` → 先记录原始想法/大纲与已有素材——**此阶段暂不预设风格、暂不配音、暂不抽视频镜头**。

### Phase 2：参考视频语法拆解（可选）

若用户提供参考视频，先按 [Reference Video Analysis](./references/reference-analysis.md) 提取“主体呈现手法、节奏呼吸、构图与转场语法”，作为下一阶段 Grill Me 的共同参照物：

```bash
python ./scripts/extract_ref_frames.py --video refs/reference.mp4 --out-dir build/ref_analysis --interval 1.0
```

产出 `build/ref_analysis/style_grammar.md`（本机装有 `rea-video` 时也可联动其节奏拆解）。

### Phase 3：Grill Me 导演前置拷问（生成导演简报与定风格前必经关卡）

按 [Grill Me 前置拷问协议](./references/grill-me.md) 与用户进行 **2–4 轮高密度交互拷问**（每次只问 1–2 个关键决策并自带推荐方案，优先使用 `ask_question`）：

1. **钉死摄影式唯一主体**，砍掉分散注意力的支线；
2. **排查逻辑断点与确立作者情感底色**；
3. **基于内容本身提出 2–3 套差异化风格与视觉母题提案**，与用户拍板方向（绝不局限于固定模板）；
4. **对齐声音策略、画幅、时长与分支专属边界**（`ai-video` 需在此确认模型选择、原生声音 vs 外部旁白、角色/场景参考图来源与 768P→2K 预算策略）。

收口产出 `build/grill_alignment.md` 并经用户确认后，再进入后续阶段。

### Phase 4：极速草稿配音与 Remotion 帧数测算（Draft Mode）

若本片使用外部旁白（`ai-video` 全原生声画模式可跳过此步），按 [两档极速配音管线](./references/tts-pipeline.md) 先用 **`--mode draft`（免费并发 `edge-tts`）** 在 2–4 秒内生成草稿旁白到 `public/audio/vo/`：

```bash
python ./scripts/tts_generate.py --mode draft --script audio/vo_script.json --out-dir public/audio/vo --fps 30
```

读取 `public/audio/vo/vo_manifest.json` 获取每句精确 `duration_frames`、`suggested_start_frame` 与 `static_file_path`。

### Phase 5：撰写导演简报（内容推导定稿风格 + 视觉世界观 + 帧轴分镜）

1. 按 [Sound & Timing Modes](./references/sound-and-beat.md) 锁定 Remotion 音轨策略（BPM 帧网格 / 语流情绪轨 / `ai-video` 原生声画混合轨）。
2. 承接 `build/grill_alignment.md`，基于 [directors-brief.template.md](./resources/directors-brief.template.md) 写出 `build/directors_brief.md`：
   - 完成**内容驱动的五维风格推导（第 3 节）**，定稿本片专属风格、视觉母题与表现手法，并固化 `visual-world.md`；
   - **`ai-video` 分支额外产出**：备齐一致性参考资产放入 `public/refs/`（人物定妆、场景母图或 Sculta 3D 道具静帧），并编写 `video/shots_manifest.json`（参考 [shots-manifest.template.json](./resources/shots-manifest.template.json)），先跑 `--plan-only` 核验所有分镜提示词、参考引用与预算后再生成；
   - 标出全片 **6–16 个审片锚点 `Anchor t`**。

### Phase 6：资产生成 + 用 Remotion Skill 构建 Studio 可编辑工程

**严格按 [Remotion 制作指南](./references/remotion-production.md) 加载本机对应的 Remotion Skill 执行**：

1. **脚手架初始化**：加载 `remotion-create` 创建项目（已有项目先读现有代码，**保留用户修改**）；按需用 `npx remotion add` 安装 `@remotion/media`、`@remotion/effects`、`@remotion/paths`、`@remotion/shapes`、`@remotion/google-fonts`、`@remotion/three` 等包。
2. **立刻拉起 Remotion Studio**：加载 `remotion-studio`，尽早启动 `npx remotion studio`（有内嵌浏览器可用 `--no-open`）。
3. **按需生成 3D / AI 视频素材**：
   - **3D 建模（`wrong-nebula/sculta`）**：按 [Sculta 3D 建模指南](./references/sculta-3d.md) 生成水密 `.glb` / 3D 静帧 `.png` / 工程蓝图 `.svg`（生成的 3D 静帧还可直接作为 `ai-video` 的 `@Image1` 产品参考图）。
   - **AI 视频分镜（`ai-video` 分支，如 MiniMax H3）**：先跑 `768P` 草稿档试拍，或扫描用户手动下载的片段：
     ```bash
     # 先 dry-run 核验分镜与参考图
     python ./scripts/video_gen.py --manifest video/shots_manifest.json --mode draft --plan-only
     # 生成 768P 草稿分镜到 public/clips/（带 SHA-256 增量缓存）
     python ./scripts/video_gen.py --manifest video/shots_manifest.json --mode draft --out-dir public/clips
     # 若已在网页端（Hailuo/可灵/Veo/Seedance）手动出片放入 public/clips/，直接扫描建表：
     python ./scripts/video_gen.py --scan-only --out-dir public/clips --fps 24
     ```
4. **编写 Studio 可直接微调的场景与剪辑轨**：加载 `remotion-interactivity` 与 `remotion-markup`：
   - 代码动效元素用 `<Interactive.Div name="...">` / `<Interactive.Path name="...">`，**内联文案、内联样式、内联 `interpolate()`**；
   - `ai-video` 分镜每个镜头作为独立 `<Sequence from={...} durationInFrames={...}><Video src={staticFile('clips/shot_01.mp4')} trimBefore={...} /></Sequence>`，配合 `@remotion/effects` 统一影调（`colorCorrection()` / `vignette()` / `lut()`）与 `<Interactive.*>` 叠加片名/字幕/结尾定版。

### Phase 7：分层作品级视觉评审、一键升终版（配音/2K视频）与导出

详细评审标准见 [Critique Loop](./references/critique-loop.md)：

1. **零视觉 Token 工程门禁**：运行 `npx tsc --noEmit` 与 `npx remotion compositions`。
2. **锚点帧极速抽帧拼图**：只渲染 6–16 个关键锚点帧：
   ```bash
   python ./scripts/remotion_preview.py --project-dir . --composition MainVideo --out-dir build/preview --times "1.5,5.2,11.0,18.5,26.0" --fps 24
   ```
3. **作品级艺术与叙事评审**：读取 1–2 张接触表，聚焦**表现手法与主题契合度（30）、全片视觉连贯性（25，含 AI 镜头跨镜一致性与影调统一）、作品整体吸引力（25）、风格辨识度与内容契合度（20）** + **Studio 可微调性**，写出 `build/critique_round_N.md`。
4. **高杠杆迭代 & Studio 交接**：未达 `总分 >= 85` 时定向优化（`ai-video` 局部不满意用 `--shots shot_03 --force` 外科手术式重抽单镜），达标后交付运行中的 Remotion Studio 供用户微调切点与排版。
5. **一键升级终版资产（全片满意后）**：
   - 外部旁白升云端终版：`python ./scripts/tts_generate.py --mode final --provider minimax --script audio/vo_script.json --out-dir public/audio/vo --fps 30`
   - `ai-video` 分镜升 2K 终版（原地覆写同名 `.mp4`）：`python ./scripts/video_gen.py --manifest video/shots_manifest.json --mode final --out-dir public/clips`
6. **按需导出最终 MP4**：仅在用户明确要求导出时，加载 `remotion-render` 执行：
   ```bash
   npx remotion render <CompositionId> out/video.mp4
   ```
