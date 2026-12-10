# Motion Studio Rules（通用工程契约与工艺基线）

本规范定义跨所有分支通用的**Remotion 工程底盘**与**基础美学底线**；不同分支专属的节奏、留白与表达方向分别由 `references/branches/` 下的分支文档与导演简报推导决定。

---

## 一、Remotion 确定性与 Studio 可编辑契约（全分支通用）

具体编码细节详见 [Remotion 制作指南](./remotion-production.md) 及本机 `remotion-interactivity`、`remotion-markup` Skill，以下为全片硬底线：

1. **帧驱动确定性**
   - 所有画面状态必须严格由 `useCurrentFrame()` 与 `interpolate()` / `interpolatePaths()` 决定（并将 `useCurrentFrame()` 尽量下沉到最小子组件以保证 Studio 实时预览流畅）。
   - **严禁使用** CSS `transition` / `animation`、Tailwind 动画类、`Date.now()`、`setTimeout` / `setInterval` 或无 seed 的 `Math.random()`（需要随机/颗粒时使用 Remotion 内置 `random(seed)` 或 `@remotion/effects` 的确定性特效）。
2. **Remotion Studio 可视化微调就绪（默认必守）**
   - 可编辑的文字、卡片、主体图形使用 `<Interactive.Div name="...">` / `<Interactive.Path name="...">`，**内联文案、内联 `style={{ ... }}`、内联 `interpolate()`**；
   - 使用 `translate`、`scale`、`rotate` 属性替代 `transform`；
   - 镜头与音轨在 JSX 上显式标注基于 `fps` 的 `from` 与 `durationInFrames`，让用户可以直接在 Studio 时间轴里拖拽微调；
   - 除非某元素是纯外部数据驱动或逐帧过程计算（且需主动告知用户），否则**默认一切核心视觉元素都应可在 Remotion Studio 直接手改**。
3. **字体与媒体资产确定性加载**
   - 字体通过 `@remotion/google-fonts` 或 `remotion-markup` 的本地字体规范加载，杜绝首帧字体回退；
   - 音视频与图片放在 `public/` 下并通过 `staticFile()` 引用，视频/音频使用 `@remotion/media` 的 `<Video>` / `<Audio>`。
4. **评审锚点记录（省 Token）**
   - 在 `build/directors_brief.md` 中为全片标出 **6–16 个关键锚点帧（`Anchor Frame` / `Anchor t`）**，供 `scripts/remotion_preview.py` 直接通过 `npx remotion render --frames=...` 精准抽帧审片。

---

## 二、通用工艺基线（Universal Craft Baseline）

### 1. 反面清单（Ban List — 全分支通用避坑）

- ❌ **无脑居中堆字**：缺乏构图意识、视线引导与主体聚焦的机械排版。
- ❌ **廉价 AI 默认视觉**：泛滥的紫蓝渐变、刺眼无由的霓虹发光、与主题无关的悬浮假数据/角标。
- ❌ **全员同步淡入淡出**：所有元素一起 `opacity: 0 -> 1`，毫无层次与呼吸。
- ❌ **图文复读机**（尤其在知识/故事分支）：把整段旁白原文直接铺在屏幕上当字幕墙。
- ❌ **炫技凌驾于主体**：动效花哨却抢走主角/核心思想的注意力。

### 2. 运动层级与构图焦点

- **摄影式主体原则**：每个镜头画面必须一眼能看出**唯一视觉主体**（Hero Element），次级元素只做托举与呼应（位移/对比度弱于主体，带适度错峰）。
- **节奏按分支差异化**（不要一刀切）：
  - **商业短片（`product-launch`）**：紧凑高能，避免超过 `1.5s` 的无推进死停；
  - **知识思想（`knowledge-essay`）**：允许并鼓励在核心图示/结论落位后保留 `0.6–1.5s` 消化窗，优先同画布增量演变；
  - **故事讲述（`storytelling`）**：允许 `1–2.5s` 慢推镜、静默与大面积留白，为情绪发酵让路。

### 3. 缓动纪律（Easing Discipline — Remotion 对应写法）

在 `interpolate()` 中有意识地使用 `Easing.bezier()` 与 `Easing.spring()`，杜绝生硬匀速跳变：

| 动效意图 | Remotion 推荐写法 | 适用语境 |
| :--- | :--- | :--- |
| **干脆入场（Entrance）** | `Easing.bezier(0.16, 1, 0.3, 1)` | 标题、UI 卡片、概念节点亮相 |
| **利落退场（Exit）** | `Easing.bezier(0.7, 0, 0.84, 0)` | 商业切镜、元素撤场 |
| **镜头推拉 / 情绪缓动** | `Easing.bezier(0.45, 0, 0.2, 1)` 或 `Easing.inOut(Easing.cubic)` | 知识画布漫游、故事片缓推与摇镜 |
| **柔和呼吸 / 渐显** | `Easing.bezier(0.25, 0.1, 0.25, 1)` | 光影变化、情绪叠化、留白文字 |
| **弹性强调** | `Easing.spring({ damping: 200 })`（缩放配 `output: 'perceptual-scale'`） | 关键交互与隐喻物理反馈（克制使用） |
| **匀速进程** | 默认线性（无 easing） | 仅用于持续旋转、时间轴/进度条或恒速平移 |

### 4. 可读性与对比底线

- 单屏核心字号层级不超过 **3 级**，主体文字与背景对比度清晰易读（原则上 ≥ 4.5:1，电影暗调画面通过局部暗角或渐变托底）。
- 留足安全边距（原则上 ≥ 画布宽度的 6%），核心主体不贴死边缘。
