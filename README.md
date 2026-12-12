# Motion Studio

一套面向 AI Agent（Antigravity / Claude Code / Cursor 等）的 **三分支工程化视频生产工作流（Skill Harness）**，基于 **Remotion + Remotion Studio** 与 **两档极速配音管线（`edge-tts` 草稿秒出 → MiniMax / 豆包 / Qwen3-TTS 云端终版，兼容本地 Voice Studio）** 构建。

> **核心理念**：单靠一句 Prompt 生成动效视频，大概率只会得到廉价的“居中大字 + 渐变背景”。真正决定成片上限的不是提示词，而是围绕它搭建的工程与导演系统（**10% Prompt + 90% Harness**）：先通过 **Grill Me** 拷问对齐主体与态度，由内容本身推导专属风格，再通过 **草稿秒出配音 + Remotion Studio 可视化直接微调 + 省 Token 作品级视觉评审** 稳定出片。

---

## 核心特性

- **三分支差异化创作**：按内容类型路由并渐进式加载对应规范，不再把商业短片套路强加给故事或科普视频：
  | 分支 | 适用内容 | 时间轴驱动 | 核心呈现语言 |
  | :--- | :--- | :--- | :--- |
  | **`product-launch`** | 产品发布片、UI 演示、品牌宣传短片（15–60s） | **BPM 节拍驱动**（如 120 BPM） | 高密度极简版式、真实 UI 特写、Bento 网格、干脆硬切与 Match Zoom |
  | **`knowledge-essay`** | 知识科普、技术/商业原理、思维模型、Video Essay | **旁白语流驱动** | 同画布空间记忆演进、视觉隐喻顿悟（Aha!）、概念图示化、拒做有声 PPT |
  | **`storytelling`** | 人物/品牌故事、历史轶事、个人经历、寓言叙事 | **旁白语流与情绪驱动** | 远-中-特电影景别、光影色温情绪弧、留白与静默张力、母题首尾呼应 |
- **Grill Me 导演前置拷问**：在写导演简报和定风格之前，先通过 2–4 轮高密度交互拷问钉死**摄影式唯一主体**、排查逻辑断点、确立作者情感底色，并基于内容给出 2–3 套差异化风格提案。
- **内容驱动的五维风格推导**：不局限于固定画风预设，在导演简报中从题材材质、情绪温度、论证/叙事结构、作者姿态出发，量身定制每部作品专属的视觉世界观与贯穿母题（Visual Motif）。
- **两档极速配音（告别本地慢推理）**：
  - **草稿期（Draft）**：免费并发 `edge-tts`，2–4 秒生成整片旁白铺进 Remotion Studio 调镜头；
  - **定稿期（Final）**：一键切换 **MiniMax / 豆包语音 / Qwen3-TTS**（也向下兼容本地 Voice Studio 与任意 OpenAI 兼容网关）覆写同名 `.mp3`，Remotion 零路径改动；
  - **全档位自带 SHA-256 增量缓存 + 多线程并发**，改 1 句只重跑 1 句，并自动用 `ffprobe` 算出 Remotion 精确帧数。
- **Remotion Studio 极速可视化微调**：全面接入 Remotion Skill 套件（`remotion-interactivity`、`remotion-markup`、`remotion-studio`、`remotion-render`），默认输出内联文案/样式/动画的 `<Interactive.*>` 组件与基于 `fps` 的独立轨道——改字、换色、挪位置或调 0.2 秒停顿，直接在 Studio 里几秒手改并写回源码，且严格保留用户手调改动。
- **零 Blender 3D 建模管线（`wrong-nebula/sculta`）**：需要 3D 产品模型、机械/结构隐喻或工程蓝图时，直接调用纯 Rust 无头引擎 `sculta-3d`（支持 MCP 与 `scripts/sculta_build.py` 带缓存构建），一次产出水密 `.glb`（接入 Remotion `<ThreeCanvas>`）、零 GPU 四视图 `.png` 预检图与 3 视图正交工程蓝图 `.svg`。
- **省 Token 作品级视觉评审闭环**：通过 `npx remotion render --frames=...` 只渲染 6–16 个关键锚点帧拼成 1–2 张接触表，集中评审**表现手法与主题契合度（30）、全片视觉连贯性（25）、作品整体吸引力（25）、风格辨识度（20）**。

---

## 完整工作流（Phase 0 → Phase 7）

```mermaid
flowchart LR
    P0["Phase 0<br/>分支路由"] --> P1["Phase 1<br/>立题与真实素材"]
    P1 --> P2["Phase 2 (可选)<br/>参考片语法拆解"]
    P2 --> P3["Phase 3<br/>Grill Me 导演拷问"]
    P3 --> P4["Phase 4<br/>Draft 极速配音测帧<br/>(edge-tts 2-4s)"]
    P4 --> P5["Phase 5<br/>导演简报与风格定稿"]
    P5 --> P6["Phase 6<br/>Remotion 可编辑构建<br/>+ 实时开启 Studio"]
    P6 --> P7["Phase 7<br/>作品级评审 & Studio 微调<br/>一键升 Final 终版配音 / 导出 MP4"]
```

1. **Phase 0 分支路由**：判定属于 `product-launch`、`knowledge-essay` 还是 `storytelling`，按需加载对应指南。
2. **Phase 1 立题与素材**：收集原始想法、文稿与真实素材（此时暂不预设画风、暂不配音）。
3. **Phase 2 参考片拆解（可选）**：对参考视频抽帧提炼“镜头与节奏语法”（学语法，不抄内容）。
4. **Phase 3 Grill Me 前置拷问**：2–4 轮导演级追问，收敛主体、情感立场与风格提案，沉淀 `build/grill_alignment.md`。
5. **Phase 4 极速草稿配音**：默认用 `--mode draft`（免费并发 `edge-tts`）秒出旁白到 `public/audio/vo/`，产出含精确帧数的 `vo_manifest.json`。
6. **Phase 5 导演简报与风格定稿**：完成内容五维风格推导，固化 `visual-world.md`（或 `brand-spec.md`）、帧轴分镜与 6–16 个评审锚点。
7. **Phase 6 Remotion 构建与早启 Studio**：脚手架初始化后立刻运行 `npx remotion studio`，按 `remotion-interactivity` 编写所有可手调场景与多轨音频。
8. **Phase 7 分层评审、升终版配音与导出**：先过 `tsc` + `remotion compositions` 零视觉 token 门禁，再抽锚点帧做 100 分作品级评审；交付 Remotion Studio 供随时微调，文案镜头定稿后一键 `--mode final` 切云端高质量终版配音，明确要求导出时渲染最终 MP4。

---

## 前置依赖

- **Node.js**（含 `npx`）与 Remotion Agent Skills（推荐安装：`npx remotion skills add`）
- **Python 3.10+** + **`edge-tts`**（`pip install edge-tts`，用于免费极速草稿配音；其余云端/本地 Provider 均只依赖 Python 标准库）
- **FFmpeg & FFprobe**（需在 `PATH` 中，用于抽帧、接触表拼图、格式转码与配音时长测量）
- **终版云端 TTS Key（按需任选一家，或使用本地 Voice Studio）**：
  - MiniMax：`MINIMAX_API_KEY`（可选 `MINIMAX_BASE_URL`）
  - 豆包语音（火山引擎）：`DOUBAO_APP_ID` + `DOUBAO_ACCESS_TOKEN`（克隆音色加 `DOUBAO_CLUSTER=volcano_icl`）
  - Qwen3-TTS（阿里云百炼）：`DASHSCOPE_API_KEY`
  - Voice Studio 本地（可选）：启动本地 `http://localhost:3900`

---

## 安装与使用

### 安装为全局 Skill（以 Antigravity 为例）

```bash
git clone https://github.com/KIC-Crack/motion-studio.git ~/.gemini/config/skills/motion-studio
pip install edge-tts
```

或放入单个项目的 `.agents/skills/motion-studio` 随仓库共享给团队。

### 触发示例

- **产品发布短片**：`用 motion-studio 为我的新产品做一个 30 秒发布视频，这是 Logo 和 UI 截图`
- **知识 / 思想视频**：`用 motion-studio 帮我做一期关于“注意力与效率悖论”的 2 分钟 Video Essay，先用 Grill Me 跟我对齐思路`
- **故事讲述短片**：`用 motion-studio 把这段创业经历做成一个有电影氛围感的 90 秒故事短片，草稿先用 edge-tts，定稿换 MiniMax`

---

## 配套脚本（`scripts/`）

| 脚本 | 用途 | 常用命令 |
| :--- | :--- | :--- |
| `scripts/extract_ref_frames.py` | 对参考视频按间隔抽帧生成接触表与粗切点 `scene_cuts.json` | `python scripts/extract_ref_frames.py --video refs/ref.mp4 --out-dir build/ref_analysis --interval 1.0` |
| `scripts/tts_generate.py` | 两档多引擎并发配音（`draft` 免费 `edge-tts` / `final` MiniMax・豆包・Qwen3・VoiceStudio），带 SHA-256 增量缓存与 Remotion 帧数清单 | 草稿：`python scripts/tts_generate.py --mode draft --script audio/vo_script.json --out-dir public/audio/vo --fps 30`<br/>终版：`python scripts/tts_generate.py --mode final --provider minimax --script audio/vo_script.json --out-dir public/audio/vo --fps 30` |
| `scripts/remotion_preview.py` | 调用 `npx remotion render --frames=...` 只渲染关键锚点帧，并自动拼成 1–2 张接触表用于审片 | `python scripts/remotion_preview.py --project-dir . --composition MainVideo --times "1.5,6.0,14.5,24.0" --fps 30` |
| `scripts/sculta_build.py` | 调用 `wrong-nebula/sculta`（`sculta-3d`）带缓存编译 `.sculta` 为水密 `.glb`、四视图 `.png` 与工程蓝图 `.svg`，附 `--strict --critique` 几何质检 | `python scripts/sculta_build.py --input models/hero.sculta --out-glb public/models/hero.glb --draw public/assets/blueprints/hero.svg --unit mm` |

---

## 仓库目录结构

```text
motion-studio/
├── SKILL.md                              # Skill 主入口与 Phase 0–7 路由
├── README.md                             # 项目说明文档
├── references/
│   ├── grill-me.md                       # Grill Me 导演前置拷问协议
│   ├── editorial-principles.md           # 知识/故事共用创作 7 大原则
│   ├── motion-studio-rules.md            # Remotion 确定性与通用工艺基线
│   ├── remotion-production.md            # Remotion Skill 协同与 Studio 可编辑铁律
│   ├── sculta-3d.md                      # wrong-nebula/sculta 3D 建模与 Remotion ThreeCanvas 集成
│   ├── tts-pipeline.md                   # 两档极速配音管线（edge-tts 草稿 + 云端终版）
│   ├── sound-and-beat.md                 # BPM 节拍轨 & 语流情绪轨混音规范
│   ├── reference-analysis.md             # 参考视频 7 维风格语法拆解
│   ├── critique-loop.md                  # 省 Token 作品级评审闭环与 Studio 交接
│   └── branches/
│       ├── product-launch.md             # 分支 A：产品发布与商业动效
│       ├── knowledge-essay.md            # 分支 B：知识、思想与观点传达
│       └── storytelling.md               # 分支 C：叙事故事讲述
├── resources/
│   ├── brand-spec.template.md            # 商业品牌资产规范模板
│   ├── visual-world.template.md          # 内容推导视觉世界观模板
│   └── directors-brief.template.md       # 三分支导演简报模板（含五维风格推导）
└── scripts/
    ├── extract_ref_frames.py             # 参考视频抽帧与切点检测
    ├── tts_generate.py                   # 两档多引擎并发配音与增量缓存脚本
    ├── remotion_preview.py               # Remotion 锚点抽帧与接触表拼图
    └── sculta_build.py                   # Sculta 3D 资产构建脚本（GLB / PNG / SVG + 缓存）
```
