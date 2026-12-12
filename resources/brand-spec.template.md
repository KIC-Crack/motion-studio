# Brand Spec（品牌视觉与资产规范模板）

> 复制本文件到项目目录 `brand-spec.md` 并填入真实品牌信息。未提供真实资产时，必须向用户确认占位方案，禁止自行捏造虚假品牌 Logo。

## 1. 品牌基础信息
- **品牌/产品名称**：`<Product Name>`
- **一句话定位 / 核心卖点**：`<One-line value proposition>`
- **目标受众与调性关键词**：`<e.g. 极简、克制、工程精密、温暖亲和>`
- **结尾 CTA**：`<e.g. Try free at example.com>`

## 2. 色彩系统（Color Tokens）
- **主背景（Primary Canvas）**：`#0B0D10`（深色底） / `#F7F7F5`（浅色底）
- **次级卡片面（Surface）**：`#151921`
- **主文字（Text Primary）**：`#F5F7FA`
- **次级文字（Text Muted）**：`#8A94A6`
- **唯一高光强调色（Accent — 每屏限 1 处焦点）**：`#3B82F6`
- **描边 / 分割线（Border）**：`rgba(255, 255, 255, 0.10)`

## 3. 字体系统（Typography）
- **标题字体（Display）**：`<e.g. Inter / Geist / Noto Sans SC Bold>`（提供本地 `.woff2` 路径或稳定字体源）
- **正文字体（Body）**：`<e.g. Inter Regular / Noto Sans SC Regular>`
- **等宽/数据字体（Mono，可选）**：`<e.g. JetBrains Mono>`

## 4. 真实素材清单（Remotion 静态目录：`public/`）
- [ ] `public/assets/logo.svg`（矢量 Logo，含浅色/深色反白版本，代码中用 `staticFile('assets/logo.svg')` 引用）
- [ ] `public/assets/ui_*.png`（高清产品界面截图或组件图，建议 2x 分辨率）
- [ ] `public/audio/voice_ref.wav`（可选：5–15 秒品牌人声克隆样本，供云端克隆或本地 Voice Studio 使用）
- [ ] `public/audio/bgm.mp3`（可选：指定 BPM 的背景音乐文件）

## 5. 品牌禁忌（Do Not）
- 禁止拉伸或给 Logo 添加投影/发光；
- 禁止使用清单之外的高饱和彩色渐变。
