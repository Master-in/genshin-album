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
│  └─ _headers                 # Cloudflare Pages 响应头
├─ functions/
│  └─ api/[[path]].js          # Pages Function：/api/* 反向代理（带离线兜底）
├─ assets-src/                 # 章节正文的源文件（构建时复制进 public/assets）
├─ tools/
│  ├─ build.py                 # 从原始镜像重新生成本项目
│  └─ preview.mjs              # 本地预览服务器（模拟 Pages + /api）
└─ README.md
```

---

## 部署到 Cloudflare Pages

### 方式一：Git 集成（推荐）

1. Cloudflare Dashboard → **Workers & Pages → Create → Pages → Connect to Git**
2. 选择仓库 `Master-in/genshin-album`
3. 构建配置：
   - Framework preset：**None**
   - Build command：**留空**
   - Build output directory：**`public`**
4. Save and Deploy

> `functions/` 必须与 `public/` 同级（仓库根目录），Pages 会自动把
> `functions/api/[[path]].js` 注册为 `/api/*` 的 Function。

### 方式二：命令行直接上传

```bash
npx wrangler pages deploy public --project-name genshin-album
```

### 本地预览

```bash
node tools/preview.mjs 8788
# 打开 http://127.0.0.1:8788/
```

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
