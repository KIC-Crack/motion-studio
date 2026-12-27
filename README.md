# Motion Studio

一套面向 AI Agent（Antigravity / Claude Code / Cursor 等）的 **四分支工程化视频生产工作流（Skill Harness）**，以 **Remotion + Remotion Studio** 为统一工程与精剪中枢，融合 **两档极速配音（`edge-tts` 草稿 → 云端终版）**、**无头 3D 建模（`wrong-nebula/sculta`）** 与 **AI 视频生成模型大片管线（如 MiniMax H3 / Hailuo 3）**。

> **核心理念**：单靠一句 Prompt 生成视频，往往既缺乏整体连贯性又极难微调。真正决定成片上限的是外围导演与工程系统（**10% Prompt + 90% Harness**）：先过 **Grill Me** 拷问对齐主体与态度，由内容本身推导专属风格，再按最合适的生产路线出片，最后统一在 **Remotion Studio** 实时微调、调色包装并通过 **省 Token 作品级评审** 稳定交付。

---

## 核心特性

- **四分支差异化创作**：按内容与画面形态路由，渐进式加载对应规范：
  | 分支 | 适用内容 | 画面生产与时间轴 | 核心呈现语言 |
  | :--- | :--- | :--- | :--- |
  | **`product-launch`** | 产品发布片、UI 演示、品牌宣传短片（15–60s） | **代码动效 + BPM 节拍驱动** | 高密度极简版式、真实 UI 特写、Bento 网格、干脆硬切与 Match Zoom |
  | **`knowledge-essay`** | 知识科普、技术/商业原理、思维模型、Video Essay | **代码图示 + 旁白语流驱动** | 同画布空间记忆演进、视觉隐喻顿悟（Aha!）、概念图示化、拒做有声 PPT |
  | **`storytelling`** | 人物/品牌故事、历史轶事、个人经历、寓言叙事 | **代码/插画电影感 + 语流情绪驱动** | 远-中-特电影景别、光影色温情绪弧、留白与静默张力、母题首尾呼应 |
  | **`ai-video`** | 实拍电影质感、复杂人物表演、自然物理/奇观大片、TVC（如 **MiniMax H3**） | **视频生成模型出分镜（768P→2K）+ Remotion Studio 精剪/调色/包装** | 多模态参考锁一致（`@Image1` / 首尾帧）、原生立体声或外部旁白、Remotion 统一影调与叠字 |
- **Grill Me 导演前置拷问**：在写导演简报、定风格或调用视频模型之前，先通过 2–4 轮高密度交互拷问钉死**摄影式唯一主体**、排查逻辑断点、确立作者情感底色，并基于内容给出 2–3 套差异化风格提案。
- **内容驱动的五维风格推导**：不局限于固定画风预设，在导演简报中从题材材质、情绪温度、论证/叙事结构、作者姿态出发，量身定制每部作品专属的视觉世界观与贯穿母题（Visual Motif）。
- **AI 视频模型省钱试拍 + Studio 精剪（`ai-video`）**：
  - 以 **MiniMax H3（Hailuo 3）** 为默认旗舰范例（支持 V2 全模态 `content` 数组与 V1 扁平接口、4–15s 24fps、原生 32kHz 立体声与 `@Image1`/`@Video1`/`@Audio1` 多参考）；
  - 实行 **768P 草稿试拍 → Remotion Studio 精剪与统一调色 → 仅对留用镜头升 2K 终版**，内置 SHA-256 增量缓存与 `--shots` 单镜外科手术式重抽；
  - 同步提供 `--scan-only` 扫描模式：在网页端（海螺/可灵/Veo/Seedance）手动出片放入 `public/clips/` 也能一键接入同一套 Remotion 精剪管线。
- **两档极速配音（告别本地慢推理）**：草稿期免费并发 `edge-tts`（2–4 秒铺好整片），定稿期一键切换 **MiniMax / 豆包语音 / Qwen3-TTS**（向下兼容本地 Voice Studio）覆写同名 `.mp3`，带 SHA-256 增量缓存与 Remotion 精确帧数测算。
- **零 Blender 3D 建模管线（`wrong-nebula/sculta`）**：需要 3D 产品模型、机械隐喻或工程蓝图时，调用纯 Rust 无头引擎 `sculta-3d` 一次产出水密 `.glb`（接入 Remotion `<ThreeCanvas>`）、零 GPU 四视图 `.png`（还可直接作为 MiniMax H3 的 `@Image1` 精准产品参考图）与 3 视图工程蓝图 `.svg`。
- **Remotion Studio 极速可视化微调 & 省 Token 作品级评审**：默认输出可在 Studio 直接点选拖拽的 `<Interactive.*>` 图层与独立视频/音频剪辑轨；审片通过 `npx remotion render --frames=...` 只渲染 6–16 个关键锚点帧拼成 1–2 张接触表，集中评审手法、连贯性与作品吸引力。

---

## 完整工作流（Phase 0 → Phase 7）

```mermaid
flowchart LR
    P0["Phase 0<br/>四分支路由"] --> P1["Phase 1<br/>立题与真实素材"]
    P1 --> P2["Phase 2 (可选)<br/>参考片语法拆解"]
    P2 --> P3["Phase 3<br/>Grill Me 导演拷问"]
    P3 --> P4["Phase 4 (按需)<br/>Draft 极速配音<br/>(edge-tts 2-4s)"]
    P4 --> P5["Phase 5<br/>导演简报、风格定稿<br/>& 分镜/参考锚点"]
    P5 --> P6["Phase 6<br/>Remotion 可编辑构建<br/>+ 按需 Sculta 3D / AI 视频 768P 草稿"]
    P6 --> P7["Phase 7<br/>作品级评审 & Studio 微调<br/>一键升终版配音/2K视频 / 导出 MP4"]
```

---

## 前置依赖

- **Node.js**（含 `npx`）与 Remotion Agent Skills（推荐安装：`npx remotion skills add`）
- **Python 3.10+** + **`edge-tts`**（`pip install edge-tts`，用于免费极速草稿配音；其余脚本均仅依赖 Python 标准库）
- **FFmpeg & FFprobe**（需在 `PATH` 中，用于抽帧、接触表拼图、格式转码与音视频时长探测）
- **按需配置的云端 API Key**：
  - **MiniMax（同时用于 H3 视频生成 + 终版 TTS）**：`MINIMAX_API_KEY`（国内默认 `https://api.minimaxi.com`，国际站设 `MINIMAX_BASE_URL=https://api.minimax.io`）
  - **豆包语音（火山引擎 TTS）**：`DOUBAO_APP_ID` + `DOUBAO_ACCESS_TOKEN`
  - **Qwen3-TTS（阿里云百炼 TTS）**：`DASHSCOPE_API_KEY`
  - **Voice Studio 本地（可选）**：`http://localhost:3900`

---

## 安装与使用

```bash
git clone https://github.com/KIC-Crack/motion-studio.git ~/.gemini/config/skills/motion-studio
pip install edge-tts
```

### 触发示例

- **产品发布短片**：`用 motion-studio 为我的新产品做一个 30 秒发布视频，这是 Logo 和 UI 截图`
- **知识 / 思想视频**：`用 motion-studio 帮我做一期关于“注意力与效率悖论”的 2 分钟 Video Essay，先用 Grill Me 跟我对齐思路`
- **故事讲述（动效）**：`用 motion-studio 把这段创业经历做成一个有电影氛围感的 90 秒动态图形故事短片`
- **AI 视频生成大片（MiniMax H3）**：`用 motion-studio 的 ai-video 分支，通过 MiniMax H3 帮我拍一条 45 秒赛博雨夜概念短片，先跑 768P 草稿进 Remotion Studio 精剪调色`

---

## 配套脚本（`scripts/`）

| 脚本 | 用途 | 常用命令 |
| :--- | :--- | :--- |
| `scripts/extract_ref_frames.py` | 对参考视频按间隔抽帧生成接触表与粗切点 `scene_cuts.json` | `python scripts/extract_ref_frames.py --video refs/ref.mp4 --out-dir build/ref_analysis --interval 1.0` |
| `scripts/tts_generate.py` | 两档多引擎并发配音（`draft` 免费 `edge-tts` / `final` MiniMax・豆包・Qwen3・VoiceStudio），带增量缓存与 Remotion 帧数清单 | 草稿：`python scripts/tts_generate.py --mode draft --script audio/vo_script.json --out-dir public/audio/vo --fps 30`<br/>终版：`python scripts/tts_generate.py --mode final --provider minimax --script audio/vo_script.json --out-dir public/audio/vo --fps 30` |
| `scripts/video_gen.py` | **AI 视频分镜生成与扫描（MiniMax H3 V2/V1）**：`768P` 草稿 → `2K` 终版、增量缓存、单镜重抽、`--plan-only` 预检与 `--scan-only` 手动素材入库 | 预检：`python scripts/video_gen.py --manifest video/shots_manifest.json --mode draft --plan-only`<br/>草稿：`python scripts/video_gen.py --manifest video/shots_manifest.json --mode draft --out-dir public/clips`<br/>扫描：`python scripts/video_gen.py --scan-only --out-dir public/clips --fps 24` |
| `scripts/sculta_build.py` | 调用 `wrong-nebula/sculta`（`sculta-3d`）带缓存编译 `.sculta` 为水密 `.glb`、四视图 `.png` 与工程蓝图 `.svg`，附 `--strict --critique` 几何质检 | `python scripts/sculta_build.py --input models/hero.sculta --out-glb public/models/hero.glb --draw public/assets/blueprints/hero.svg --unit mm` |
| `scripts/remotion_preview.py` | 调用 `npx remotion render --frames=...` 只渲染关键锚点帧，并自动拼成 1–2 张接触表用于审片 | `python scripts/remotion_preview.py --project-dir . --composition MainVideo --times "1.5,6.0,14.5,24.0" --fps 24` |

---

## 仓库目录结构

```text
motion-studio/
├── SKILL.md                              # Skill 主入口与四分支 Phase 0–7 路由
├── README.md                             # 项目说明文档
├── references/
│   ├── grill-me.md                       # Grill Me 导演前置拷问协议
│   ├── editorial-principles.md           # 内容创作共用 7 大原则
│   ├── motion-studio-rules.md            # Remotion 确定性与通用工艺基线
│   ├── remotion-production.md            # Remotion Skill 协同与 Studio 可编辑铁律
│   ├── sculta-3d.md                      # wrong-nebula/sculta 3D 建模与 Remotion 集成
│   ├── tts-pipeline.md                   # 两档极速配音管线（edge-tts 草稿 + 云端终版）
│   ├── sound-and-beat.md                 # BPM / 语流情绪 / AI 原生声画三模式混音规范
│   ├── reference-analysis.md             # 参考视频 7 维风格语法拆解
│   ├── critique-loop.md                  # 省 Token 作品级评审闭环与 Studio 交接
│   └── branches/
│       ├── product-launch.md             # 分支 A：产品发布与商业动效
│       ├── knowledge-essay.md            # 分支 B：知识、思想与观点传达
│       ├── storytelling.md               # 分支 C：叙事故事讲述（代码/插画）
│       └── ai-video.md                   # 分支 D：AI 视频生成模型大片（MiniMax H3 等）
├── resources/
│   ├── brand-spec.template.md            # 商业品牌资产规范模板
│   ├── visual-world.template.md          # 内容推导视觉世界观模板
│   ├── directors-brief.template.md       # 四分支导演简报模板（含五维风格推导）
│   └── shots-manifest.template.json      # AI 视频分镜清单模板（768P 草稿 / 2K 终版）
└── scripts/
    ├── extract_ref_frames.py             # 参考视频抽帧与切点检测
    ├── tts_generate.py                   # 两档多引擎并发配音与增量缓存脚本
    ├── video_gen.py                      # MiniMax H3 分镜生成、增量缓存与手动素材扫描
    ├── sculta_build.py                   # Sculta 3D 资产构建脚本（GLB / PNG / SVG + 缓存）
    └── remotion_preview.py               # Remotion 锚点抽帧与接触表拼图
```
