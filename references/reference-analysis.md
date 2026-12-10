# 参考视频拆解指南（Reference Video Analysis）

本步骤的目标是**“偷师语法与手法，不抄内容”**：通过分析标杆视频的构图、节奏、视觉隐喻、转场与情绪/论证推进手法，提炼出结构化的风格语法模板，再服务于本项目自身的主体与表达。

---

## 一、提取参考素材

### 路径 A：通用脚本快速抽帧（推荐默认）

当用户提供本地参考视频（如 `refs/reference.mp4`）时，运行配套脚本生成带时间戳的接触表和粗切点：

```bash
python scripts/extract_ref_frames.py \
  --video refs/reference.mp4 \
  --out-dir build/ref_analysis \
  --interval 1.0 \
  --cols 4
```

*(短片商业参考可用 `--interval 0.5`；中长篇知识/故事参考建议用 `--interval 1.5 ~ 2.5` 节省视觉 token。)*

### 路径 B：联动 `rea-video`（可选进阶）

如果本机已安装 `rea-video` Skill 且需要深度拆解参考片的叙事线、音频 BPM、声画结构与包装图层，可先用 `rea-video decompose` 产出 `video/content.md`、`video/rhythm.md` 与 `audio.png`，直接提取其叙事与视觉语法喂入 Director's Brief。

---

## 二、必须提取的 7 项“风格与表达语法”

阅读接触表与切点后，输出结构化的 `build/ref_analysis/style_grammar.md`：

1. **主体呈现手法（Subject Framing — 摄影思维）**
   - 参考片如何确立画面的唯一主体？是用景别对比、留白、高光聚焦、还是抽象视觉隐喻来托举核心概念/角色？
2. **节奏与呼吸曲线（Pacing & Breathing Curve）**
   - 镜头平均时长与快慢交替规律；在哪些关键瞬间刻意加速制造冲击，又在哪些瞬间放慢/留白让信息或情绪沉淀？
3. **构图与空间连续性（Composition & Spatial Continuity）**
   - 构图风格（不对称网格 / 居中仪式感 / Bento / 漫游式大画布 / 电影三景别）；画面是频繁清屏硬切，还是在同一空间内增量演变？
4. **转场与镜头语言（Transition & Camera Vocabulary）**
   - 招牌转场方式（硬切、Match Zoom、遮罩擦除、叠化、前景遮挡、元素形变衔接），列出 2–3 种可复用招式。
5. **色彩、质感与情绪弧线（Color, Texture & Emotional Arc）**
   - 底色质感（纯黑、暖纸、胶片颗粒、几何渐变）、主色与强调色占比，以及整片是否存在随剧情/论证推进的明暗或色温变化？
6. **文字与声音的分工方式（Text-to-Voice Ratio）**
   - 画面上文字密度有多高？是靠大字本身当视觉主体，还是极度克制文字、靠画面隐喻与旁白互补？
7. **严禁照搬清单（Do Not Copy）**
   - 剥离参考片的具体文案、Logo、角色造型与商业资产，仅保留上述结构语法，全面迁移到本项目的 `brand-spec.md` 或 `visual-world.md` 中。
