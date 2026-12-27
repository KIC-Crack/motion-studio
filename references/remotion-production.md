# Remotion 制作、Studio 实时微调与渲染接入指南

本 Skill 的视频工程制作、实时预览与渲染全面委托给本机已安装的 **Remotion Skill 套件**，核心目标不只是“代码能出片”，更要保证**所有文案、颜色、位置、缩放、关键帧与镜头时长都能在 Remotion Studio 里直接点选微调**，避免为改几个字或调 0.2 秒反复等 Agent 重跑。

---

## 一、本机 Remotion Skill 协同路由（按需加载，不重复抄写文档）

进入工程搭建与编码阶段时，按任务直接加载以下对应 Skill：

| 阶段 / 需求 | 加载对应 Remotion Skill | 职责 |
| :--- | :--- | :--- |
| **总路由与后续微调** | `remotion-best-practices` | 后续修改与全局规范入口；**严格保留用户在 Studio 里手动做过的修改** |
| **新建项目与脚手架** | `remotion-create` | 用 `npx create-video@latest --yes --blank --no-tailwind ...` 初始化项目，**搭完立刻起 Studio** |
| **启动实时可视化编辑** | `remotion-studio` | 运行 `npx remotion studio`（有内嵌浏览器时可用 `--no-open`），让用户边看边调 |
| **Studio 直接可编辑规范（必读！）** | `remotion-interactivity` | 让每个图层、文字、颜色、路径和关键帧都在 Remotion Studio 可点选、拖拽并写回代码 |
| **场景编排、音频与特效（必读！）** | `remotion-markup` | 多场景切换、Connected Compositions、`@remotion/media` 音视频、`@remotion/effects` 质感特效、字体加载、Zod 参数化 |
| **抽帧审片与最终导出** | `remotion-render` | 用 `--frames=...` 极速抽审片锚点帧；用户明确要求导出时再执行 `npx remotion render [id] out/video.mp4` |
| **按需扩展能力** | `remotion-captions` / `remotion-elements` / `remotion-maps` / `remotion-multimedia` | 字幕卡点、现成动效组件库、地理路径动画、媒体信息探测 |
| **3D 建模与 3D 镜头** | [Sculta 3D 指南](./sculta-3d.md) + `remotion-markup/3d.md` | 用 `wrong-nebula/sculta` 零 GPU 生成 `.glb` / 3D 静帧 `.png` / 工程蓝图 `.svg`，接入 `@remotion/three` `<ThreeCanvas>`（严格用 `useCurrentFrame()`，禁用 `useFrame()`） |
| **AI 视频素材精剪（`ai-video`）** | [AI 视频生成分支](./branches/ai-video.md) + `remotion-markup` | 将 MiniMax H3 等模型生成的 `public/clips/*.mp4` 写成独立 `<Sequence><Video trimBefore={...} /></Sequence>` 可拖拽轨道，用 `@remotion/effects` 统一影调并叠加 `<Interactive.*>` 标题与字幕 |

---

## 二、Remotion Studio 极速微调设计铁律（解决“微调耗时太久”）

为了确保用户打开 Remotion Studio 就能直接动手微调而不必等 AI 改代码，写组件时**默认必须满足以下 7 条 Studio 可编辑规范**（完整细则见 `remotion-interactivity` 与 `remotion-markup`）：

1. **所有需要独立微调的元素使用 `Interactive.*` 并给清晰中文/英文 `name`**
   - 文字、标题、卡片、图形用 `<Interactive.Div name="主标题">`、SVG 路径用 `<Interactive.Path name="核心母题线">`；
   - 纯布局容器或底层装饰保持普通 HTML，不要把不需要手调的骨架弄成满屏无用图层。
2. **固定文案直接内联写在 JSX 里**
   - 写 `<Interactive.Div name="开场钩子">效率越高，真的越自由吗？</Interactive.Div>`，不要把只用一次的文案抽到外部常量数组里（抽成常量后 Studio 无法直接双击改字）。
3. **样式与动画全部内联，不用 `transform`**
   - `style={{ fontSize: 72, color: '#F5F7FA', ... }}` 直接写明面值，**禁止对象展开 `...baseStyle`、禁止引用外部颜色常量**；
   - 位置、缩放、旋转必须用 **`translate`、`scale`、`rotate`** 独立 CSS 属性，**禁用 `transform: ...`**；
   - 动画用内联 `interpolate(frame, [0, 1 * fps], ...)` 直接写在属性上（缩放建议带 `output: 'perceptual-scale'`），不要先算成变量再传进去。
4. **镜头时间轴可直接在 Studio 拖拽裁剪**
   - 用 `const { fps } = useVideoConfig()` 在 JSX 节点上写 `from={...}` 与 `durationInFrames={...}`（如 `from={4 * fps}`），每段场景、每条旁白 `<Audio>`、每条音效都有独立可拖拽的 JSX 轨道节点；
   - 复杂多幕作品善用 **Connected Compositions**，让每一幕既能在总时间轴整体预览，又能点进去单独微调内部节奏。
5. **Composition 元数据与 `defaultProps` 内联 + Zod Schema（高层一键改参数）**
   - 在 `src/Root.tsx` 中内联写出 `id`、`width`、`height`、`fps`、`durationInFrames`、`defaultProps`（不抽常量、不做 `as Props` 类型断言），并可配合 Zod `schema` 暴露整片配色/全局节奏等右侧栏控制项。
6. **严禁覆盖用户已在 Studio 里做出的手调修改（Preserve User Changes）**
   - 用户在 Studio 里拖过位置、改过字号/文案、调过帧数后，Studio 会直接改写源码。后续继续协作修改时，**必须先读取当前文件并尊重用户改动，绝不能拿旧记忆整文件覆盖**。
7. **尽早拉起 Remotion Studio**
   - 脚手架搭好并安装完依赖后，**写第一行镜头前就启动 `npx remotion studio`**；后续每完成一幕，用户都能在 Studio 里秒级预览和随时打断微调。

---

## 三、资产与内容衍生质感在 Remotion 中的落地

- **统一放进 `public/`**：所有真实品牌 Logo/UI 截图、由 `tts_generate.py` 生成的逐句 `.mp3` 旁白（`public/audio/vo/`，草稿与终版同名无缝替换）、BGM（`public/audio/bgm.*`）、SFX（`public/audio/sfx/`）全部放入 `public/`，代码中统一通过 `staticFile('...')` 引用，保证 Remotion Studio 实时带声播放。
- **用 `@remotion/effects` 落地导演简报推导出的专属风格**：
  - 纸质/编辑部肌理 → `paper()`、`noise()`、`halftone()`、`vignette()`
  - 电影暗房/胶片/情绪光影 → `colorCorrection()`、`curves()`、`lut()`、`lightLeak()`、`vignette()`、`radialProgressiveBlur()`
  - 复古终端/工业精密感 → `scanlines()`、`dotGrid()`、`gridlines()`、`chromaticAberration()`
  - *(注：`<Interactive.*>` / `<AbsoluteFill>` / `<Sequence>` 如需加特效，按 `remotion-markup` 规范包一层 `<HtmlInCanvas effects={[...]}>`；安装扩展包统一使用 `npx remotion add <pkg>`。)*
