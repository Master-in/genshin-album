# 果壳里的提瓦特 · 静态镜像站

「原神 · 提瓦特纪念站」（`act.mihoyo.com/ys/event/e20261204album`）的完整前端静态资源镜像，
已本地化全部 CDN 依赖并移除登录限制，可直接部署到 **Cloudflare Pages**。

- 线上页面：<https://act.mihoyo.com/ys/event/e20261204album/index.html>
- 原始发布版本：`61204book@v0.0.4`

---

## 目录结构

```
.
├─ public/                     # ← Cloudflare Pages 输出目录（静态站点根）
│  ├─ index.html               # 入口页
│  ├─ vendors_*.js             # 第三方依赖（Vue / xstate / three.js / axios / spine…）
│  ├─ styles_*.js              # 业务逻辑（页面组件、状态机）
│  ├─ index_*.js               # 应用入口 + 资源清单
│  ├─ styles_*.css
│  ├─ images/                  # 站点美术资源（67 张）
│  ├─ medias/                  # 背景音乐 eternal-anamnesis.mp3
│  ├─ assets/
│  │  ├─ font_generate/        # 动态字体（fontConfig + woff/woff2）
│  │  ├─ mi18n/                # 文案包（活动文案 / 登录文案 / 浏览器提示）
│  │  ├─ entry/                # 入口页 logo、标语、分享图、扫码图
│  │  ├─ browser-tips/         # 浏览器兼容提示页插图
│  │  ├─ icon/                 # favicon / apple-touch-icon
│  │  ├─ og/                   # 分享封面
│  │  ├─ chapters/             # 「旅行者」「派蒙」正文页 + 封面 + BGM
│  │  └─ data/                 # /api/* 的本地数据快照
│  ├─ vendor/                  # 本地化的第三方 SDK 与社交分享图标
│  ├─ _headers                 # Cloudflare Pages 响应头
│  └─ _routes.json             # 仅 /api/* 走 Function，静态资源直出
├─ functions/
│  └─ api/[[path]].js          # Pages Function：返回 /api/* 的本地数据快照
├─ assets-src/                 # 章节正文的源文件（构建时复制进 public/assets）
├─ tools/
│  ├─ build.py                 # 从原始镜像重新生成本项目
│  └─ preview.mjs              # 本地预览服务器（模拟 Pages + /api）
└─ README.md
```

---

## 部署到 Cloudflare Pages

> ⚠️ **必须建 Pages 项目，不能建 Worker 项目。**
> 如果你在 Dashboard 里建的是 **Worker**（部署命令是 `npx wrangler deploy`），
> 那 `functions/` 目录**不会被识别**，`/api/*` 会一直是 404，点击「剥开果壳」没反应。
> Workers 和 Pages 是两种产品，不能原地互转，需要新建一个 Pages 项目。
> 判断方法：访问 `/index.html`，Pages 返回 **308**，Workers 返回 **307**。

### 方式一：Git 集成（推荐，可自动持续部署）

1. 打开 <https://dash.cloudflare.com> → 左侧 **Workers & Pages**
2. 点 **Create**
3. **关键**：在弹窗里**切换到 `Pages` 标签页**，然后选 **Connect to Git**
   （默认停在 `Workers` 标签，直接下一步会建错成 Worker）
4. 授权 GitHub，选择仓库 `Master-in/genshin-album` → **Begin setup**
5. 构建配置按下面填写：

   | 项目 | 值 |
   | --- | --- |
   | Project name | `genshin-album`（决定域名前缀） |
   | Production branch | `main` |
   | Framework preset | **None** |
   | Build command | **留空**（重要：不要填 `npx wrangler deploy`） |
   | Build output directory | **`public`** |
   | Root directory | **留空 / `/`**（必须是仓库根，否则找不到 `functions/`） |

6. 点 **Save and Deploy**，等 1～3 分钟
7. 完成后访问 `https://genshin-album.pages.dev`

> 构建日志里应该出现 `Compiled Worker successfully` 和
> `Parsed N valid header rules`，**不应该**出现任何 `wrangler deploy` 字样。

> **关键**：`functions/` 必须留在仓库根目录（与 `public/` 同级）。
> Cloudflare 会自动把 `functions/api/[[path]].js` 注册成 `/api/*` 的 Function，
> 章节数据就靠它返回。如果只上传 `public/` 的内容而丢掉 `functions/`，
> 页面能打开但书廊是空的。

### 方式二：命令行直接上传（最快）

```bash
# 首次会打开浏览器让你登录 Cloudflare
npx wrangler pages deploy public --project-name genshin-album
```

> `wrangler pages deploy` 会**自动查找当前工作目录下的 `functions/`** 并一起构建上传
> （源码里是 `customFunctionsDirectory || path.join(process.cwd(), "functions")`），
> 所以只要在仓库根目录执行，Function 就会生效。部署日志里出现
> `Compiled Worker successfully` 即表示 Function 已被识别。
>
> 若在别的目录执行，需要用 `--cwd` 指到仓库根目录，否则会找不到 `functions/`。
>
> ⚠️ 这里必须用 **`pages deploy`**，不是 `deploy`。后者是 Worker 命令，
> 会报 `Missing entry-point to Worker script or to assets directory` 并部署失败。

### 方式三：Dashboard 直接拖拽

适合不想装工具的情况：

1. **Workers & Pages → Create → Pages → Upload assets**
2. 项目名填 `genshin-album`
3. 把 `public` 文件夹整个拖进去 → **Deploy**

> ⚠️ 拖拽上传**不包含** `functions/`，`/api/*` 会返回 404，书廊打不开。
> 仅适合只想看入口页和 3D 场景的情况。需要完整功能请用方式一或方式二。

### 本地预览

两种方式，任选：

```bash
# 1) 轻量预览（无需安装依赖，模拟 Pages + /api）
node tools/preview.mjs 8788

# 2) 真实 Pages 运行时（workerd，与线上一致，含 _headers / _routes.json）
npx wrangler pages dev public --port 8788
```

然后打开 <http://127.0.0.1:8788/>。

> 仓库里没有 `wrangler.toml`（Git 集成不需要它），所以 `pages dev`
> 必须显式带上 `public` 目录参数，否则会报
> `Must specify a directory of static assets to serve`。

> Windows 下如果 `wrangler pages dev` 报
> `CreateDirectory: 拒绝访问; path = miniflare-email-store`，
> 是 workerd 无法写系统临时目录导致的，指定一个工作目录内的临时目录即可：
>
> ```powershell
> $env:TMPDIR="$PWD\.wrangler-runtime"; $env:TMP=$env:TMPDIR; $env:TEMP=$env:TMPDIR
> npx wrangler pages dev public --port 8788
> ```

### 部署前自检

```bash
# 产物应该是 178 个文件、约 58.5 MB
python tools/build.py --src ../genshin-album-work/raw --out public
```

已确认符合 Pages 限制：

- 单文件上限 25 MiB —— 最大文件 5.2 MB（背景音乐）✓
- 单次部署文件数上限 20,000 —— 实际 178 个 ✓
- 单次部署体积上限 25 GiB —— 实际 58.5 MB ✓

### 部署后验证

```bash
# 这两个都必须返回 JSON（retcode: 0），不能是 404
curl https://<你的域名>/api/index
curl https://<你的域名>/api/chapter/list
```

如果返回 404，说明 `functions/` 没有被构建，检查：
1. 项目是不是建成了 Worker（`/index.html` 返回 307 就是 Worker）
2. Root directory 是否留空
3. Build command 是否误填了 `npx wrangler deploy`

---

## 本地化改造清单

| 内容 | 原地址 | 现在 |
| --- | --- | --- |
| 页面主资源 | `act.mihoyo.com/ys/event/e20261204album/*` | 同目录相对路径 |
| 图片 / 音频 | 同上 | `/images/*`、`/medias/*` |
| Vue 2.7.16 / 2.6.11 | `webstatic.mihoyo.com/dora/...` | `/vendor/dora/*` |
| 账号 / 登录 / 埋点 SDK | `webstatic.mihoyo.com/dora/biz/...` | `/vendor/dora/*` |
| 浏览器兼容提示 | 同上 | `/vendor/dora/mihoyo-browser-tips.js` |
| 活动文案 i18n | `fastcdn.mihoyo.com/mi18n/...` | `/assets/mi18n/...` |
| 登录文案 i18n | `webstatic.mihoyo.com/admin/mi18n/...` | `/assets/mi18n/...` |
| 动态字体 | `act-webstatic.mihoyo.com/font_generate/...` | `/assets/font_generate/...` |
| 分享图标（37 张） | `fastcdn.mihoyo.com/static-resource-v2/...` | `/vendor/social/*` |
| APM 埋点 SDK | `act.mihoyo.com/common/event/...` | 从 `index.html` 移除 |
| h5log 统计 SDK | `webstatic.mihoyo.com/dora/...` | 本地空实现 stub |
| 活动接口 | `act-hk4e-api.mihoyo.com/event/e20261204album` | `/api/*`（返回本地数据快照） |
| 章节正文（20 页） | `fastcdn.mihoyo.com/.../upload/*.jpg` | `/assets/chapters/ch{1,2}/*.jpg` |

全部改动都是**字符串级替换**，未改动打包结构与业务代码，页面表现与原站一致。

### 登录已移除

原站的「剥开果壳」会先校验米哈游通行证登录态（`.mihoyo.com` 域下的
`ltoken_v2` / `ltuid_v2` 等 cookie）。静态镜像部署在独立域名下无法携带这些
cookie，因此本项目：

- 把 `styles_*.js` 中的 `checkLogin` 直接返回 `true`，跳过通行证弹窗；
- 在 `index.html` 中隐藏顶栏的「登录」入口；
- `/api/index`、`/api/chapter/list` 直接返回随站点部署的本地数据快照，
  页面无需任何登录即可完整浏览。

---

## 章节正文

`assets-src/` 保存了从登录态活动接口抓取的原始数据与页面图，构建时复制到
`public/assets/`：

```
assets-src/
├─ chapters/
│  ├─ ch1/   # 旅行者篇：12 页正文 + 封面/图标/BGM
│  └─ ch2/   # 派蒙篇：  8 页正文 + 封面/图标
└─ data/
   ├─ chapters.json   # /api/chapter/list 的本地快照
   └─ index.json      # /api/index 的本地快照
```

页面图原为 4961×7016（单张最大 7.8 MB），已等比缩放到 2768×3915、
JPEG quality 88 并启用 progressive，整体从 84 MB 降到 23 MB，阅读画质依然充足。

| 章节 | 正文页数 | 封面 | 图标 | BGM |
| --- | --- | --- | --- | --- |
| 旅行者 | 12 | ✓ | ✓ | ✓ |
| 派蒙 | 8 | ✓ | — | — |

第 3、4 章在原站即为空内容（2027-01-15 才开放），书廊中显示为「未解锁」状态，
与原站一致。

---

## 版权

页面美术、文案、音频等素材版权归 **米哈游 / HoYoverse** 所有。
本项目仅作技术镜像与学习交流用途，请勿用于商业用途。
