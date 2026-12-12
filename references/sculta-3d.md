# 3D 建模与资产管线（`wrong-nebula/sculta` + Remotion 3D）

凡是视频中需要 **3D 物体、硬件产品模型、机械/结构剖面、空间几何隐喻或工程蓝图** 时，统一接入 **`wrong-nebula/sculta`**（纯 Rust 1.2MB 无头 3D 建模引擎，NPM 包 `sculta-3d`，零 Blender 依赖、零 GPU 毫秒级预览、严格水密流形几何），再无缝接入 Remotion 渲染。

---

## 一、什么时候启用 Sculta？

- **`product-launch`（商业短片）**：硬件产品壳体、精密零件爆炸/拆解视图、3D 质感几何徽章、立体文字（`text3d`）。
- **`knowledge-essay`（知识/思想）**：抽象结构的 3D 空间隐喻、齿轮/杠杆/光学/拓扑装置，或**先展示 Sculta 生成的 2D 工程蓝图 SVG 描边，再无缝过渡到 3D 实体旋转**。
- **`storytelling`（故事讲述）**：贯穿全片的标志性 3D 视觉母题物件（如一盏灯、怀表、建筑剪影、纪念碑、钥匙等）。

---

## 二、两种调用方式（MCP 优先，无 MCP 自动走 CLI 脚本）

### 方式 A：通过 Sculta MCP（交互迭代最快）

在 MCP 配置文件（如 `~/.gemini/config/mcp_config.json`）加入：

```json
{
  "mcpServers": {
    "sculta": {
      "command": "npx",
      "args": ["-y", "-p", "sculta-3d", "sculta-mcp"]
    }
  }
}
```

*(Windows 若提示 PowerShell 拦截 `npx.ps1`，可将 `"command"` 设为 `"npx.cmd"`。)*
MCP 暴露 4 个核心工具：`eval`、`inspect`、`tx`、`export`；多部件装配务必传 `scene=true`。

### 方式 B：通过配套脚本 `scripts/sculta_build.py`（零安装、带缓存）

自动调用本机 `sculta` 或 `npx.cmd -y sculta-3d`（内置 SHA-256 增量缓存，源码未改 0 秒跳过）：

```bash
# 随时查询最新 Sculta-Pipe 语法或专题（deform / curves / uv / remesh / scene）
python scripts/sculta_build.py --spec
python scripts/sculta_build.py --spec curves

# 一键编译 .sculta -> GLB 模型 + 四视图 PNG 预检 + 工程蓝图 SVG + 几何质检
python scripts/sculta_build.py \
  --input models/hero.sculta \
  --out-glb public/models/hero.glb \
  --preview build/3d_preview/hero_quad.png \
  --draw public/assets/blueprints/hero.svg \
  --unit mm
```

---

## 三、Sculta-Pipe 编写要点与零 Token 预检

写 `.sculta` 源码前如需确认原语/操作名，先跑 `python scripts/sculta_build.py --spec` 查实时语法，**不要靠猜**：

```sculta
// 示例：带倒角与 PBR 金属材质的精密法兰件（Z-up，支持语义选择器）
units("mm")
body = box(80, 80, 14)
  | bevel(vertical, 8, segs=3)
  | bevel(top_rim, 2, segs=2)
  | cut(cyl(18, 20))
  | cut(cyl(5, 20), at=[(-26,-26,0), (-26,26,0), (26,-26,0), (26,26,0)])
  | mat("anodized_slate", color=(0.18, 0.22, 0.28), metallic=0.85, roughness=0.28)
```

**关键防坑点**：
1. **多零件装配必加 `--scene`**：默认 `sculta eval` 只导出最后一个被修改的命名部件；`sculta_build.py` 默认开启 `--scene`（单零件可用 `--no-scene`）。
2. **先过 `--strict --critique` 零视觉 Token 几何质检**：自动拦截非水密/自交/穿模问题，再扫一眼 `build/3d_preview/*_quad.png` 四视图确认造型正确后，才放进 Remotion。
3. **直接赋予 PBR 材质**：用 `mat(name, color=(r,g,b), metallic=..., roughness=..., emissive=...)` 提前定好与导演简报情绪色板匹配的材质，进 Three.js 立刻有高级质感。

---

## 四、三种落地到 Remotion 的方式（按需选择最省力的形态）

### 形态 1：实时 3D 镜头（`.glb` → Remotion `<ThreeCanvas>`）

需要自由运镜、3D 旋转、多角度推拉时使用，严格遵守本机 `remotion-markup/3d.md` 规范：

1. 安装依赖（用 `npx remotion add` 保持版本严格一致）：
   ```bash
   npx remotion add @remotion/three
   npm install three @types/three @react-three/fiber @react-three/drei
   ```
2. 将 `.glb` 放入 `public/models/`，通过 `useGLTF(staticFile('models/hero.glb'))` 加载到 `<ThreeCanvas width={width} height={height}>` 中；
3. **Remotion 3D 四条硬约束**：
   - **严禁使用 `useFrame()`**（否则渲染必闪烁），一切相机运动、模型旋转与位移必须由 `useCurrentFrame()` + `interpolate()` 确定性驱动；
   - `<ThreeCanvas>` 内的所有 `<Sequence>` 必须写 **`layout="none"`**；
   - **始终配置完整灯光**（至少 `ambientLight` + 主/轮廓 `directionalLight`）；
   - **把关键 3D 参数暴露给 Remotion Studio**：将旋转起始角、缩放、相机距离、主光色温等放进 `<Composition>` 的内联 `defaultProps` + Zod `schema`，实现在 **Studio 右侧栏实时拖拽微调 3D 机位与打光**！

### 形态 2：零 WebGL 轻量化 3D 道具图（`--render` → `<CanvasImage>`）

只需要一个精致的 3D 物件当视觉道具/图标、不需要连续 360° 运镜时：
- 用 `sculta_build.py --preview public/assets/3d/hero.png --view iso --size 1024` 毫秒级输出工作室级静帧；
- 在 Remotion 里直接作为 2D 图层配合 `<Interactive.Div>`，零 WebGL 开销、Studio 里可直接拖拉缩放。

### 形态 3：工程蓝图矢量动画（`--draw` → SVG 描边入场）

特别适合 `knowledge-essay` 与 `product-launch` 的高质感转场：
- 导出 `--draw public/assets/blueprints/hero.svg`（三视图正交线框）；
- 在 Remotion 中用 SVG 路径 `strokeDasharray` / `strokeDashoffset` 做“工程蓝图线条勾勒 → 叠化/切换为真实 3D 模型”的招牌视觉手法。
