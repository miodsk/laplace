# untitled-pixi-live2d-engine 使用指南

> PixiJS v8 Live2D 渲染引擎，支持 Cubism 2 / 3 / 4 / 5 模型
> 版本: 1.2.0 | [GitHub](https://github.com/Untitled-Story/untitled-pixi-live2d-engine)

---

## 目录

- [安装](#安装)
- [入口选择](#入口选择)
- [快速开始](#快速开始)
- [核心概念](#核心概念)
- [完整 API](#完整-api)
  - [Live2DModel 类](#live2dmodel-类)
  - [动画控制](#动画控制)
  - [嘴形同步 / 声音](#嘴形同步--声音)
  - [表情](#表情)
  - [焦点追踪](#焦点追踪)
  - [点击检测](#点击检测)
  - [事件系统](#事件系统)
  - [配置选项](#配置选项)
  - [全局配置](#全局配置)
- [纹理 LOD 策略](#纹理-lod-策略)
- [像素命中检测 (extra)](#像素命中检测-extra)
- [常见问题](#常见问题)

---

## 安装

```bash
npm install untitled-pixi-live2d-engine
```

### 依赖

| 包 | 版本 | 说明 |
|---|---|---|
| `pixi.js` | `^8.13.1` | Peer dependency |
| `@pixi/sound` | `^6.0.1` | Peer dependency |

### 外部运行时

Cubism 模型需要对应版本的外部运行时库（在 HTML 中先加载或自行提供）：

| Cubism 版本 | 运行时文件 | 获取方式 |
|---|---|---|
| **2.1 (Legacy)** | `live2d.min.js` | [CDN](https://cdn.jsdelivr.net/gh/dylanNew/live2d/webgl/Live2D/lib/live2d.min.js) |
| **3 / 4 / 5 (Modern)** | `live2dcubismcore.min.js` | 官方 [Cubism 5 SDK for Web](https://www.live2d.com/download/cubism-sdk/download-web/) 下载 |

---

## 入口选择

| 导入路径 | 支持的 Cubism | 需要运行时 |
|---|---|---|
| `untitled-pixi-live2d-engine` | 2 + 3/4/5 | 两者都需要 |
| `untitled-pixi-live2d-engine/cubism-legacy` | 仅 2.1 | `live2d.min.js` |
| `untitled-pixi-live2d-engine/cubism` | 仅 3/4/5 | `live2dcubismcore.min.js` |
| `untitled-pixi-live2d-engine/extra` | — | 不依赖 Cubism（工具类） |

```ts
// 同时支持 Cubism 2 和 3/4/5（推荐）
import { Live2DModel, Live2DPlugin } from 'untitled-pixi-live2d-engine'

// 仅 Cubism 2.1
import { Live2DModel } from 'untitled-pixi-live2d-engine/cubism-legacy'

// 仅 Cubism 3/4/5
import { Live2DModel } from 'untitled-pixi-live2d-engine/cubism'

// 工具类
import { HitAreaFrames } from 'untitled-pixi-live2d-engine/extra'
```

---

## 快速开始

```ts
import { Application, extensions } from 'pixi.js'
import {
  configureCubismSDK,
  Live2DModel,
  Live2DPlugin,
} from 'untitled-pixi-live2d-engine'

// 必须在创建 Pixi renderer 之前注册
extensions.add(Live2DPlugin)

const app = new Application()
await app.init({
  resizeTo: window,
  preference: 'webgl',
  autoDensity: true,
  resolution: window.devicePixelRatio,
})
document.body.appendChild(app.canvas)

// 可选：增大 Cubism 5 工作内存（默认 16MB，多模型需增大）
// configureCubismSDK({ memorySizeMB: 32 })

// 加载模型
const model = await Live2DModel.from('path/to/model.model3.json')
model.anchor.set(0.5)
model.position.set(app.screen.width / 2, app.screen.height / 2)

app.stage.addChild(model)
```

---

## 核心概念

### 架构分层

```
Live2DModel (Container)
  └── internalModel (InternalModel)
        ├── coreModel (Cubism 原生模型)
        ├── motionManager (MotionManager) — 主动�管理器
        ├── parallelMotionManager[] — 并行动��管理器
        ├── focusController (FocusController) — 视线追踪
        ├── pose / physics — 姿势 / 物理
        └── hitAreas — 点击区域定义
```

- **`Live2DModel`**: 继承 `PIXI.Container`，像普通 PixiJS 显示对象一样使用
- **`InternalModel`**: 封装 Cubism 核心模型，管理动画、物理、姿势等
- **`MotionManager`**: 处理动��播放、优先级调度、声音同步
- **`Live2DPlugin`**: PixiJS v8 扩展，通过 `WebGLPipes` 集成 Live2D 渲染

### 动优先级

| 优先级 | 值 | 说明 |
|---|---|---|
| `MotionPriority.NONE` | 0 | 无优先级（不能分配给动） |
| `MotionPriority.IDLE` | 1 | 低优先级，用于自动空闲动画 |
| `MotionPriority.NORMAL` | 2 | 中优先级（默认） |
| `MotionPriority.FORCE` | 3 | 高优先级，总是覆盖当前动 |

优先级相同时新动��不会覆盖正在播放的动。

---

## 完整 API

### Live2DModel 类

`Live2DModel` 继承 `PIXI.Container`，具有完整的 PixiJS 显示对象能力。

#### 静态方法

```ts
// 异步加载（推荐）
Live2DModel.from(
  source: string | JSONObject | ModelSettings,
  options?: Live2DFactoryOptions
): Promise<Live2DModel>

// 同步创建（资源未加载，需等 'load' 事件）
Live2DModel.fromSync(
  source: string | JSONObject | ModelSettings,
  options?: Live2DFactoryOptions
): Live2DModel

// 用法
const model = await Live2DModel.from('shizuku.model.json')
const model = await Live2DModel.from(jsonObject)
const model = await Live2DModel.fromSync('model.json')
model.once('load', () => app.stage.addChild(model))
```

#### 属性

| 属性 | 类型 | 说明 |
|---|---|---|
| `internalModel` | `InternalModel` | 内部模型实例（'ready' 事件后才可用） |
| `textures` | `Texture[]` | PixiJS 纹理数组 |
| `anchor` | `ObservablePoint` | 锚点，类似 `PIXI.Sprite`，(0,0) 左上 (1,1) 右下 |
| `transform` | `Live2DTransform` | 变换对象 |
| `elapsedTime` | `DOMHighResTimeStamp` | 自创建以来的运行时间 (ms) |
| `deltaTime` | `DOMHighResTimeStamp` | 上一帧到当前帧的时间差 (ms) |
| `automator` | `Automator` | 自动更新/交互控制 |

---

### 动画控制

```ts
// 播放动（最常用）
model.motion('idle', 0)                                  // group, index
model.motion('tap', 0, MotionPriority.FORCE)             // 指定优先级
model.motion('tap', 0, MotionPriority.NORMAL, {
  sound: 'audio.mp3',                                    // 伴随音效
  volume: 0.5,
  expression: 'smile',                                   // 伴随表情
  resetExpression: true,                                 // 播完后重置表情
  onFinish: () => console.log('动结束'),
  onError: (e) => console.error(e),
})

// 随机播放指定组的动
// 默认为 IDLE 优先级

// 最后帧定格（不自动回到 idle）
model.motionLastFrame('pose', 0)

// 并行播放多个动
model.parallelMotion([
  { group: 'upper_body', index: 0 },
  { group: 'lower_body', index: 1 },
])

// 多动最后帧定格
await model.parallelLastFrame([
  { group: 'arm', index: 0 },
  { group: 'expression', index: 2 },
])

// 停止所有动
model.stopMotions()
```

#### 动��完成后的行为

- **普通 `motion()`**: 播放完毕后根据 `MotionState` 自动调度 idle 动（如果设置了 idle 分组）
- **`motionLastFrame()` / `parallelLastFrame()`**: 定格在最后一帧，不会自动恢复
- **手动控制完成**: 用 `onFinish` 回调解耦后续逻辑

> 注意：`model.motion()` 返回的 Promise 在**动开始播放时**即 resolve，不是在动结束时。如需结束时执行逻辑必须用 `onFinish` 回调。

---

### 嘴形同步 / 声音

```ts
// 播放声音并触发嘴形同步
model.speak('audio.mp3')
model.speak('audio.mp3', {
  volume: 0.5,
  expression: 'surprised',       // 播放时叠加表情
  resetExpression: true,          // 播完后重置
  onFinish: () => console.log('播放完毕'),
  onError: (e) => console.error(e),
})

// 停止播放
model.stopSpeaking()
```

### 表情

```ts
model.expression('angry')    // 按名称
model.expression(2)           // 按索引
model.expression()            // 随机表情
```

### 焦点追踪

控制模型的视线/头部跟随。

```ts
// 平滑跟随
model.focus(x, y)

// 立即定位
model.focus(x, y, true)

// 坐标范围：-1 ~ 1（相对于模型画布）
```

### 点击检测

```ts
// 事件监听
model.on('hit', (hitAreaNames: string[]) => {
  console.log('点击区域:', hitAreaNames)
  if (hitAreaNames.includes('body')) {
    model.motion('tap_body', 0)
  }
})

// 手动检测
model.tap(worldX, worldY)

// 获取命中的区域名称
const hits = model.hitTest(worldX, worldY)
```

### 事件系统

```ts
model.on('hit', (names: string[]) => {})
model.on('settingsJSONLoaded', (json: JSONObject) => {})
model.on('settingsLoaded', (settings: ModelSettings) => {})
model.on('textureLoaded', (textures: Texture[]) => {})
model.on('modelLoaded', (internalModel: InternalModel) => {})
model.on('poseLoaded', (pose: unknown) => {})
model.on('physicsLoaded', (physics: unknown) => {})
model.on('ready', () => {})       // 核心资源加载完成
model.on('load', () => {})        // 全部资源加载完成
```

### 坐标转换

```ts
// 世界坐标 → 模型画布坐标
const modelPoint = model.toModelPosition(new Point(worldX, worldY))
```

### 配置选项

```ts
const model = await Live2DModel.from('model.json', {
  // === 动管理 ===
  motionPreload: 'ALL' | 'IDLE' | 'NONE',  // 默认 NONE
  idleMotionGroup: 'Idle',                   // 空闲动分组
  checkMotionConsistency: false,

  // === 呼吸 ===
  breathDepth: 1.0,

  // === 嘴形同步 ===
  lipSyncGain: 1.5,
  lipSyncWeight: 0.4,

  // === 高精度遮罩 ===
  useHighPrecisionMask: true | 'auto',

  // === 自动控制 ===
  autoUpdate: true,       // 自动更新 ticker
  autoHitTest: true,      // 自动点击检测
  autoFocus: true,        // 自动追踪鼠标位置
  ticker: undefined,      // 自定义 Ticker（默认 PIXI.Ticker.shared）

  // === 纹理 LOD ===
  textureOptions: {
    lod: 'full',                          // 'full' | 'single-auto' | false
    lodScaleThreshold: 0.5,
    lodTextureSizeThreshold: 4096,
    lodMaxLevel: undefined,
    lodFilter: 'linear',
  },

  // === Cubism 加载 ===
  crossOrigin: undefined,
  onLoad: () => {},
  onError: (e: Error) => {},
})
```

### 全局配置

```ts
import { config } from 'untitled-pixi-live2d-engine'

config.logLevel = config.LOG_LEVEL_WARNING  // 日志级别
config.sound = true                          // 启用声音
config.fftSize = 512                         // 嘴形同步 FFT 大小

// Cubism 5 工作内存（必须在加载模型前调用）
configureCubismSDK({ memorySizeMB: 32 })
```

---

## 纹理 LOD 策略

对大图集（4096px+）提供三种 LOD 策略：

| 策略 | 说明 |
|---|---|
| `'full'` | 生成完整 mipmap 链（默认） |
| `'single-auto'` | 根据模型实际屏幕大小动态生成降采样纹理，减少 VRAM |
| `false` | 仅使用原始纹理 |

```ts
const model = await Live2DModel.from('model.json', {
  textureOptions: { lod: 'single-auto' },
})
```

---

## 像素命中检测 (extra)

`HitAreaFrames` 继承 `PIXI.Graphics`，可显示模型的像素级点击区域边界（调试用）：

```ts
import { HitAreaFrames } from 'untitled-pixi-live2d-engine/extra'

const frames = new HitAreaFrames()
// 自动监听 PointerMove，高亮悬停的命中区域
```

---

## 常见问题

### Q: 加载多个模型后某些模型停止更新？

通常是因为 Cubism 5 工作内存不足。在加载模型前增加内存：

```ts
configureCubismSDK({ memorySizeMB: 32 })
```

### Q: 动类型中 `sprite` 和 `preset` 等参数 ID 被忽略？

使用 `ignoreParamIds` 选项：

```ts
model.motion('idle', 0, MotionPriority.NORMAL, {
  ignoreParamIds: ['ParamAngleX', 'ParamAngleY'],
})
```

### Q: 如何获取模型的原生参数/部分？

```ts
const params = model.internalModel.coreModel.parameters
const parts = model.internalModel.coreModel.parts
const drawables = model.internalModel.coreModel.drawables

// 直接设置参数值（实时变形）
params.values[paramIndex] = newValue
```

### Q: 动完成后不自动回到 idle？

如果模型设置中没有定义 idle 分组，或者想精确控制：

```ts
model.motion('tap', 0, MotionPriority.NORMAL, {
  onFinish: () => model.motion('idle', 0),
})
```

### Q: 如何销毁模型？

```ts
model.destroy({ children: true, texture: true, baseTexture: true })
```
