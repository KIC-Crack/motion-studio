---
name: motion-studio
description: >-
  End-to-end deterministic video production harness powered by the Remotion skill suite
  (`remotion-best-practices`, `remotion-create`, `remotion-studio`, `remotion-interactivity`,
  `remotion-markup`, `remotion-render`) with three specialized creative branches:
  (1) Product Launch & Brand Motion Graphics, (2) Knowledge, Ideas & Video Essays, and
  (3) Cinematic Narrative Storytelling. Features a mandatory pre-brief Grill Me creative interview,
  content-driven style derivation in the Director's Brief, two-stage fast TTS (free concurrent
  edge-tts drafts + one-command cloud final upgrade via MiniMax/Doubao/Qwen3-TTS or Voice Studio),
  headless 3D modeling via `wrong-nebula/sculta` (`sculta-3d` -> GLB/PNG/SVG into Remotion `<ThreeCanvas>`),
  Studio-editable interactive Remotion compositions, and a token-efficient holistic visual critique loop.
  当用户要求制作产品发布/品牌动效短片、知识科普/思想观点视频（Video Essay）、或叙事故事类动态图形视频，
  并使用 Grill Me 前置拷问对齐 + Remotion & Remotion Studio 实时可视化微调 + 两档极速配音 + Sculta 3D 建模 + 作品级视觉评审闭环出片时触发此 Skill。
---

# Motion Studio：三分支 Remotion 工程化视频生产工作流（Harness）

核心理念：
1. **内容决定风格**：先选创作分支，在写导演简报和定风格之前先过 **Grill Me 前置拷问**，由内容本身生长出专属视觉风格；
2. **两档极速配音**：草稿期用免费并发 **`edge-tts`**（2–4 秒铺好整片时间轴），文案与镜头定稿后再一键切换 **MiniMax / 豆包 / Qwen3-TTS**（亦兼容本地 Voice Studio）覆盖同名音频升级终版，内置 SHA-256 增量缓存；
3. **Remotion Studio 实时可微调**：视频工程全面使用本机 **Remotion Skill 套件**，默认按 `remotion-interactivity` 编写可在 **Remotion Studio 里直接双击改字、换色、拖拽位置与时间轴**的交互组件。

---

## 第一步：分支路由（Phase 0 — 必先判定，只读对应分支）

根据用户的创作目标，先锁定唯一主分支（若目标模糊，在 Phase 3 Grill Me 一起敲定）：

| 分支 ID | 适用内容 | 时间轴驱动 | 视觉设定模板 | 必读指南（按需加载） |
| :--- | :--- | :--- | :--- | :--- |
| **`product-launch`** | 产品发布片、UI 展示、品牌宣传、高能商业短片（15–60s） | **BPM 节拍驱动** | [brand-spec.template.md](./resources/brand-spec.template.md) | [产品发布分支](./references/branches/product-launch.md) |
| **`knowledge-essay`** | 知识科普、技术/商业原理、思维模型、观点与思想表达 | **旁白语流驱动** | [visual-world.template.md](./resources/visual-world.template.md) | [共用创作原则](./references/editorial-principles.md) + [知识思想分支](./references/branches/knowledge-essay.md) |
| **`storytelling`** | 人物/品牌故事、历史轶事、个人经历、寓言与情绪叙事短片 | **旁白语流与情绪驱动** | [visual-world.template.md](./resources/visual-world.template.md) | [共用创作原则](./references/editorial-principles.md) + [故事讲述分支](./references/branches/storytelling.md) |

> **知识思想 & 故事讲述的 4 条底盘铁律**（完整 7 条见 [editorial-principles.md](./references/editorial-principles.md)）：
> 1. 逻辑因果严密，但保留作者真实的个人情感底色与态度；
> 2. 像摄影一样先钉死唯一**主体（Subject）**，再由内容本身推导出专属风格与视觉母题；
> 3. 音画互补，严禁沦为把旁白抄上屏幕的“有声 PPT”；
> 4. 视觉评审聚焦**表现手法、全片连贯性与作品吸引力**，琐碎微调直接交给 Remotion Studio 秒改。

---

## 标准 Remotion 项目结构

```text
<project>/
├── brand-spec.md 或 visual-world.md  # 按分支选用：商业品牌规范 / 推导落地的视觉世界观
├── public/                           # Remotion 静态资产（staticFile() 读取，Studio 实时播放）
│   ├── assets/                       # Logo、UI 截图、配图、Sculta 蓝图 SVG / 3D 静帧、本地字体
│   ├── models/                       # 可选：Sculta 导出的水密 .glb 3D 模型（供 <ThreeCanvas> 加载）
│   └── audio/
│       ├── vo/                       # 逐句旁白 .mp3（草稿/终版同名无缝替换）+ vo_manifest.json
│       ├── bgm.*                     # 背景音乐
│       └── sfx/                      # 音效与环境音
├── models/                           # 可选：Sculta-Pipe 3D 源码（*.sculta）
├── audio/
│   └── vo_script.json                # 分镜/分段旁白脚本（含 draft / final 音色配置）
├── refs/                             # 可选：参考视频
├── src/
│   ├── Root.tsx                      # 内联 Composition 元数据、defaultProps 与 Zod schema
│   ├── MainVideo.tsx                 # 总时间轴（音轨 + 多幕 Sequence / TransitionSeries）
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
1. 严禁跳过 **Phase 3（Grill Me 拷问）** 直接拍脑袋定风格或生成导演简报（除非用户明确要求跳过）；
2. 严禁跳过 **Phase 5（导演简报）** 直接盲写 Remotion 场景代码；
3. 工程脚手架就绪后**尽早拉起 Remotion Studio**，且所有场景默认按 `remotion-interactivity` 编写，**绝不覆盖用户在 Studio 手调过的改动**；
4. 严禁跳过 **Phase 7（作品级视觉评审）**，且**仅在用户明确要求导出时再渲染完整 MP4**（平时优先交付 Remotion Studio 实时可编辑预览）。

### Phase 1：环境检查、立题与真实素材收集

1. 检查工具：`node` / `npx`、`ffmpeg`、`ffprobe`、`python`；如需配音，校验极速草稿引擎（`edge-tts`）：
   ```bash
   python ./scripts/tts_generate.py --mode draft --health-only
   ```
2. 通读通用工艺基线与 Remotion 协作指南：[Motion Studio Rules](./references/motion-studio-rules.md) + [Remotion 制作指南](./references/remotion-production.md)。
3. 梳理原始想法/文稿与已有真实素材（后续放入 Remotion 项目的 `public/assets/`）：
   - `product-launch` → 复制 [brand-spec.template.md](./resources/brand-spec.template.md) 为 `brand-spec.md`；
   - `knowledge-essay` / `storytelling` → 先记录原始想法/大纲与素材——**此阶段暂不预设视觉风格、暂不急着配音**。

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
4. **对齐旁白策略（草稿 `edge-tts` + 终版 MiniMax/豆包/Qwen3/Voice Studio）、画幅、大致时长与避雷红线**。

收口产出 `build/grill_alignment.md` 并经用户确认后，再进入后续阶段。

### Phase 4：极速草稿配音与 Remotion 帧数测算（Draft Mode）

基于 `build/grill_alignment.md` 敲定的文案与节奏，按 [两档极速配音管线](./references/tts-pipeline.md) 先用 **`--mode draft`（免费并发 `edge-tts`）** 在 2–4 秒内生成草稿旁白到 `public/audio/vo/`（无旁白片跳过此步；如果用户希望一步直接出云端终版，可直接传 `--mode final --provider minimax|doubao|qwen`）：

```bash
python ./scripts/tts_generate.py --mode draft --script audio/vo_script.json --out-dir public/audio/vo --fps 30
```

读取 `public/audio/vo/vo_manifest.json` 获取每句精确 `duration_frames`、`suggested_start_frame` 与 `static_file_path`（如 `"audio/vo/s01_hook.mp3"`）。修改某几句文案后重跑会自动命中增量缓存，只重跑改动句。

### Phase 5：撰写导演简报（内容推导定稿风格 + 视觉世界观 + 帧轴分镜）

1. 按 [Sound & Timing Modes](./references/sound-and-beat.md) 锁定 Remotion 音轨策略（BPM 帧网格 或 语流情绪轨）。
2. 承接 `build/grill_alignment.md`，基于 [directors-brief.template.md](./resources/directors-brief.template.md) 写出 `build/directors_brief.md`：
   - 完成**内容驱动的五维风格推导（第 3 节）**，把 Grill Me 拍板的方向定稿为本片专属风格、材质（含可用的 `@remotion/effects`）、视觉母题与表现手法；
   - 知识/故事分支同步将色板情绪弧、材质与字体参数固化为 `visual-world.md`（参考 [visual-world.template.md](./resources/visual-world.template.md)）；
   - 排布完整分镜表，标出 Remotion Studio 可手调元素与 **6–16 个审片锚点 `Anchor t`**。

### Phase 6：用 Remotion Skill 构建 Studio 可编辑工程并拉起实时预览

**严格按 [Remotion 制作指南](./references/remotion-production.md) 加载本机对应的 Remotion Skill 执行**：

1. **脚手架初始化**：加载 `remotion-create` 创建项目（如已有 Remotion 项目则跳过并先读取现有代码，**保留用户修改**）；按需用 `npx remotion add` 安装 `@remotion/media`、`@remotion/effects`、`@remotion/paths`、`@remotion/shapes`、`@remotion/google-fonts`、`@remotion/three` 等包。
2. **立刻拉起 Remotion Studio**：加载 `remotion-studio`，在开始写镜头前就启动 `npx remotion studio`（有内嵌浏览器可用 `--no-open`），让用户实时看到每一幕并随时干预。
3. **3D 建模与资产生成（仅当导演简报需要 3D 物件/蓝图时）**：按 [Sculta 3D 建模指南](./references/sculta-3d.md) 优先调用 Sculta MCP 或运行 `scripts/sculta_build.py`，用 `wrong-nebula/sculta` 生成水密 `.glb`（放入 `public/models/`）、四视图预检 `.png` 与可选工程蓝图 `.svg`，再按 `remotion-markup/3d.md` 接入 `<ThreeCanvas>`（严禁使用 `useFrame()`，必须由 `useCurrentFrame()` 驱动）。
4. **编写 Studio 可直接微调的场景与音轨**：加载 `remotion-interactivity` 与 `remotion-markup`（如涉及字幕/组件库/地图，按需加载 `remotion-captions` / `remotion-elements` / `remotion-maps`）：
   - 文字、卡片、路径用 `<Interactive.Div name="...">` / `<Interactive.Path name="...">`，**内联文案、内联样式、内联 `interpolate()`**，用 `translate`/`scale`/`rotate` 替代 `transform`；
   - 在 `src/Root.tsx` 中内联 `<Composition>` 元数据与 `defaultProps`（可配 Zod `schema` 暴露全局配色/文案控项）；
   - 将旁白（`staticFile('audio/vo/s01.mp3')`）、BGM、SFX 作为独立 `<Sequence><Audio ... /></Sequence>` 排入时间轴，方便 Studio 内直接听音拖拽对齐。

### Phase 7：分层作品级视觉评审、一键升终版配音与导出

详细评审标准见 [Critique Loop](./references/critique-loop.md)：

1. **零视觉 Token 工程门禁**：运行 `npx tsc --noEmit` 与 `npx remotion compositions` 确认零编译与构架错误。
2. **锚点帧极速抽帧拼图**：只渲染简报标出的 6–16 个关键锚点帧（调用 `remotion-render` 的 `--frames`）：
   ```bash
   python ./scripts/remotion_preview.py --project-dir . --composition MainVideo --out-dir build/preview --times "1.5,5.2,11.0,18.5,26.0" --fps 30
   ```
3. **作品级艺术与叙事评审**：读取 1–2 张接触表（`build/preview/contact_sheet_*.jpg`），聚焦**表现手法与主题契合度（30）、全片视觉连贯性（25）、作品整体吸引力（25）、风格辨识度与内容契合度（20）** + **Studio 可微调性**，写出 `build/critique_round_N.md`。
4. **高杠杆迭代 & Studio 交接**：未达 `总分 >= 85` 时只做手法/构图/母题级改造（最多 2 轮）。达标后**交付运行中的 Remotion Studio 链接**供用户随时做细节微调。
5. **一键升级终版配音（若草稿期使用了 `edge-tts`）**：当文案与镜头全部满意后，执行一条命令无缝替换为高质量云端终版（同名 `.mp3` 自动覆盖，按更新后的 `vo_manifest.json` 核对少量帧差即可）：
   ```bash
   python ./scripts/tts_generate.py --mode final --provider minimax --script audio/vo_script.json --out-dir public/audio/vo --fps 30
   ```
6. **按需导出最终 MP4**：仅在用户明确要求导出时，加载 `remotion-render` 执行：
   ```bash
   npx remotion render <CompositionId> out/video.mp4
   ```
