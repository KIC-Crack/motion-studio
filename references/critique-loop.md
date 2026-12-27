# 导演简报、作品级视觉评审与 Studio 交互微调闭环

本环节将 **Remotion Studio 实时可编辑性** 与 **省 Token 作品级审片** 结合：Agent 负责高杠杆的“手法、连贯性、吸引力”把关，琐碎的字号/颜色/位置/微调时间留给用户在 Remotion Studio 里几秒钟直接动手完成，**不强迫反复全量导出 MP4**。

---

## 一、先完成 Grill Me 与导演简报，再写 Remotion 代码

在编写任何场景组件前，必须先完成 **Phase 3 Grill Me 前置拷问（`build/grill_alignment.md`）**，再基于 `resources/directors-brief.template.md` 产出 `build/directors_brief.md`，确认：

1. **已锁定分支与取舍**：`product-launch` / `knowledge-essay` / `storytelling` / `ai-video`，主体与避雷红线已在 `build/grill_alignment.md` 拍板；
2. **已完成内容驱动的五维风格推导**：量身定稿本片的专属视觉风格、材质（可映射到 `@remotion/effects`）、色彩情绪弧与视觉母题（Visual Motif）；
3. **已锁定 Remotion 帧轴与评审锚点（`Anchor Frames`）**：
   - 商业短片核对 BPM 帧网格；知识/故事片核对 `vo_manifest.json` 实测帧数与留白；
   - 为全片选出 **6–16 个关键锚点时间/帧号**，供下一阶段极速抽帧评审。

---

## 二、分层评审闭环（省 Token、高收益）

初版 Remotion 作品写完后（此时 Remotion Studio 已经实时打开），执行三层评审与交接：

### Layer 1：零视觉 Token 工程门禁（自动扫雷）

运行 TypeScript 与 Remotion 构架检查，把编译/资源/路径故障消灭在零视觉 token 阶段：

```bash
npx tsc --noEmit
npx remotion compositions
```

### Layer 2：Remotion 锚点帧极速抽帧拼图（极致省 Token）

调用 `scripts/remotion_preview.py`（底层使用 `remotion-render` 的 `npx remotion render [composition-id] ... --frames=... --image-format=png`，一次调用只渲染 6–16 张关键锚点帧，再用 `ffmpeg` 拼成 1–2 张接触表）：

```bash
python scripts/remotion_preview.py \
  --project-dir . \
  --composition MainVideo \
  --out-dir build/preview \
  --times "1.5,5.2,11.0,18.5,26.0,34.0" \
  --fps 30
```

*(也可以直接传帧号 `--frames "45,156,330,555,780,1020"`。)*

### Layer 3：作品级艺术与叙事评审（100 分制 Rubric）

只读取 1–2 张接触表（`build/preview/contact_sheet_*.jpg` + `preview_index.json`），扮演**导演 + 艺术总监**写出 `build/critique_round_N.md`：

| 评审维度 | 满分 | 核心追问（把 Token 花在这里！） |
| :--- | :---: | :--- |
| **1. 表现手法与主题契合度** | **30** | 这套视觉手法、构图、隐喻和动效风格，有没有把核心主体/思想/情绪真正“演”出来？是不是最贴切的表达方式，还是流于表面的文字配插画？ |
| **2. 全片视觉连贯性与统一感** | **25** | 跨镜头的色彩体系、光影情绪弧、图形/特效质感、景别变化与视觉母题（Motif）是否浑然一体，像**同一部完整作品**而不是拼贴 PPT？（`ai-video` 分支重点核查：跨镜头主角长相/服饰/道具是否保持一致，不同生成片段经 Remotion 调色后影调是否融为一体） |
| **3. 作品整体吸引力与推力** | **25** | 开头有没有钩子？中段有没有节奏起伏与视觉惊喜？结尾有没有顿悟、记忆点或余韵？ |
| **4. 风格辨识度与内容契合度** | **20** | 画面是否精准落地了**导演简报中由内容推导出的专属风格**，既有鲜明辨识度与作者/品牌气质，又彻底摆脱模板感？ |

**附加 Studio 可微调检查（必查）**：
- 核心文案、主题配色、关键主体位置与每幕/旁白时间轴，是否已按 `remotion-interactivity` 规范做成可在 Remotion Studio 直接点击修改？

> **关于静帧微错的边界**：
> - 不耗费视觉 token 抠边缘几像素或细枝末节的静帧逻辑小瑕疵；
> - 仅当问题**明显破坏观感或导致核心信息无法辨识**时才列为必改项；至于“字号偏大 4px、某标题往左挪一点、某镜头多停 0.3 秒”这类简单微调，**优先引导用户在 Remotion Studio 里直接拖拽秒改**！

---

## 三、达标迭代与 Studio 交接（何时才导出 MP4）

- **自动迭代门槛**：`总分 >= 85` 且无严重破坏观感的硬伤；未达标时只做手法/构图/母题/节奏层面的高杠杆改造（最多 2 轮，避免过度消耗时间）。
- **默认交付 Remotion Studio 实时预览（而非盲目渲染完整 MP4）**：
  - 评审通过后，确保 Remotion Studio 正在运行并把本机预览地址（如 `http://localhost:3000/<CompositionId>`）交给用户；
  - 简明列出**哪些内容可以在 Studio 里直接 5 秒改完**（例如双击改字、拖动轨道调气口、右侧 Props/Style 改色与缓动）；
  - **尊重用户微调**：用户手改后再让 Agent 改别的模块时，严禁覆盖用户改动；
- **一键升终版资产 & 按需导出最终 MP4**（遵循 `remotion-best-practices` & `remotion-render`）：
  - 外部旁白草稿升级终版：`python scripts/tts_generate.py --mode final --provider <minimax|doubao|qwen|voicestudio> --script audio/vo_script.json --out-dir public/audio/vo --fps 30`；
  - `ai-video` 分支 768P 草稿升级 2K 终版（仅需重抽问题镜头时加 `--shots shot_03 --force`）：`python scripts/video_gen.py --manifest video/shots_manifest.json --mode final --out-dir public/clips`；
  - 仅在用户明确要求导出（如“导出视频 / 渲染 MP4 / render”）时，才执行：
    ```bash
    npx remotion render <CompositionId> out/video.mp4
    ```
  - 或提醒用户也可直接点击 Remotion Studio 右上角的 **Render** 按钮可视化导出。
