#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble the deployable Cloudflare Pages project from the mirrored source files.

Usage:
    python tools/build.py --src ../genshin-album-work/raw --out public
"""
import argparse
import json
import os
import re
import shutil
import sys

# ---------------------------------------------------------------- URL rewrites

# host prefixes -> local directories (longest first)
HOST_MAP = [
    ("https://act-webstatic-testing.mihoyo.com/font_generate/", "/assets/font_generate/"),
    ("https://act-webstatic-testing.hoyoverse.com/font_generate/", "/assets/font_generate/"),
    ("https://act-webstatic-pre.mihoyo.com/font_generate/", "/assets/font_generate/"),
    ("https://act-webstatic-pre.hoyoverse.com/font_generate/", "/assets/font_generate/"),
    ("https://act-webstatic.mihoyo.com/font_generate/", "/assets/font_generate/"),
    ("https://act-webstatic.hoyoverse.com/font_generate/", "/assets/font_generate/"),
    ("https://webstatic.mihoyo.com/admin/mi18n/plat_cn/", "/assets/mi18n/plat_cn/"),
    ("https://webstatic.hoyoverse.com/admin/mi18n/plat_os/", "/assets/mi18n/plat_os/"),
    ("https://webstatic.mihoyo.com/admin/mi18n", "/assets/mi18n"),
    ("https://webstatic.hoyoverse.com/admin/mi18n", "/assets/mi18n"),
    ("https://fastcdn.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastcdn.hoyoverse.com/mi18n", "/assets/mi18n"),
    ("https://fastcdn-test.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastcdn-pre.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastcdn-test.inc-testing.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastcdn-pre.inc-pre.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastinc.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastinc-pre.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastinc-test.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastcdn.inc-static.mihoyo.com/mi18n", "/assets/mi18n"),
    ("https://fastcdn.inc-static.hoyoverse.com/mi18n", "/assets/mi18n"),
]

# whole-expression replacements inside third-party bundles
EXPR_REPLACEMENTS = [
    # dynamic h5log loader -> local no-op stub
    (
        '"https://webstatic".concat(t===Hr?"":"-test",".mihoyo.com/dora/biz/mihoyo-h5log/v1.0/main.js")',
        '"/vendor/dora/mihoyo-h5log.stub.js"',
    ),
    # dynamic analysis loader -> local bundle
    (
        '"https://webstatic".concat(r===Hr?"":"-test",".mihoyo.com/dora/biz/mihoyo-analysis/v2/main.js")',
        '"/vendor/dora/mihoyo-analysis.js"',
    ),
    # browser-tips i18n url is built by string concatenation
    (
        '"https://webstatic"+(this.isSea?".hoyoverse":".mihoyo")+".com/admin/mi18n/"'
        '+(this.isSea?"plat_oversea":"plat_cn")+"/m10081518461181/m10081518461181-"+this.lang+".json"',
        '"/assets/mi18n/plat_cn/m10081518461181/m10081518461181-"+this.lang+".json"',
    ),
    # event api -> same-origin Pages Function proxy
    ("https://act-hk4e-api.mihoyo.com/event/e20261204album", "/api"),
]

# straightforward absolute url -> local path replacements
URL_REPLACEMENTS = [
    ("https://webstatic.mihoyo.com/dora/lib/vue/2.7.16/vue.runtime.min.js", "/vendor/dora/vue.runtime.min.js"),
    ("https://webstatic.mihoyo.com/dora/lib/vue/2.6.11/vue.min.js", "/vendor/dora/vue.min.js"),
    ("https://webstatic.mihoyo.com/dora/biz/mihoyo-browser-tips/v1/main.js", "/vendor/dora/mihoyo-browser-tips.js"),
    ("https://webstatic.mihoyo.com/dora/biz/mihoyo-event-login/v2/main.js", "/vendor/dora/mihoyo-event-login.js"),
    ("https://webstatic.mihoyo.com/dora/biz/mihoyo-account-sdk/main.js", "/vendor/dora/mihoyo-account-sdk.js"),
    ("https://webstatic.mihoyo.com/dora/biz/mihoyo-analysis/v2/main.js", "/vendor/dora/mihoyo-analysis.js"),
    ("https://webstatic.mihoyo.com/dora/biz/mihoyo-h5log/v1.0/main.js", "/vendor/dora/mihoyo-h5log.stub.js"),
    ("https://ys.mihoyo.com/main/favicon.ico", "/assets/icon/favicon.ico"),
    ("https://ys.mihoyo.com/main/icon.png", "/assets/icon/icon.png"),
    (
        "https://fastcdn.mihoyo.com/static-resource-v2/2026/11/30/"
        "bcdb13a07ec5f7a365f4cb14f8ca67a7_2549386929340654693.png",
        "/assets/og/share-cover.png",
    ),
    ("https://apm.volccdn.com/mars-web/apmplus/web/html2canvas.min.js", "/vendor/apm/html2canvas.min.js"),
]


def load_social_map(src: str) -> dict:
    """fastcdn share-icon urls -> files under /vendor/social (from the mirror)."""
    mapping = {}
    map_file = os.path.join(src, "vendor", "social", "map.json")
    if os.path.exists(map_file):
        with open(map_file, "r", encoding="utf-8") as fh:
            for url, name in json.load(fh).items():
                mapping[url] = "/vendor/social/" + name
    return mapping


SOCIAL_MAP = {}


def rewrite_text(text: str) -> str:
    for old, new in EXPR_REPLACEMENTS:
        text = text.replace(old, new)
    for old, new in HOST_MAP:
        text = text.replace(old, new)
    for old, new in URL_REPLACEMENTS:
        text = text.replace(old, new)
    for old, new in SOCIAL_MAP.items():
        text = text.replace(old, new)
    return text


def rewrite_file(path: str) -> bool:
    try:
        with open(path, "r", encoding="utf-8", errors="surrogateescape") as fh:
            original = fh.read()
    except UnicodeDecodeError:
        return False
    updated = rewrite_text(original)
    if updated != original:
        with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
            fh.write(updated)
        return True
    return False


# ------------------------------------------------------------- index cleaning

def _drop_block(text: str, start_marker: str) -> str:
    """Remove the <script>...</script> block that starts with start_marker."""
    i = text.find(start_marker)
    if i < 0:
        return text
    j = text.find("</script>", i)
    if j < 0:
        return text
    return text[:i] + text[j + len("</script>"):]


def clean_index(text: str) -> str:
    text = _drop_block(text, '<script>(function(n,e,r,t,a,o,s,i,c,l,f,m,p,u){')
    text = text.replace(
        '<script src="https://act.mihoyo.com/common/event/packages/apm-helper/index.js" '
        'crossorigin="anonymous"></script>', ""
    )
    text = _drop_block(text, "<script>window.__APM_INIT_CONFIG__ =")
    text = text.replace(
        '<script src="https://webstatic.mihoyo.com/dora/biz/mihoyo-analysis/v2/main.js"></script>',
        "",
    )
    return text


# ---------------------------------------------------------------- extra files

HEADERS = """\
# Cloudflare Pages response headers
#
# 注意：Cloudflare Pages 的 _headers 规则是「累加」而非「覆盖」，
# 所以根路径规则里不能写 Cache-Control，否则会和下面的规则叠加成两个值。
# 这里只放通用安全头，缓存策略交给各子目录/文件规则。

/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: geolocation=(), microphone=(), camera=()

# 带内容哈希的静态资源，可长期缓存
/assets/*
  Cache-Control: public, max-age=31536000, immutable

/vendor/*
  Cache-Control: public, max-age=31536000, immutable

/images/*
  Cache-Control: public, max-age=31536000, immutable

/medias/*
  Cache-Control: public, max-age=31536000, immutable

# 入口页与业务脚本需要每次校验
/index.html
  Cache-Control: public, max-age=0, must-revalidate

/index_*.js
  Cache-Control: public, max-age=0, must-revalidate

/styles_*.js
  Cache-Control: public, max-age=0, must-revalidate

/vendors_*.js
  Cache-Control: public, max-age=0, must-revalidate
"""


# _routes.json: 只让 /api/* 调用 Pages Function，静态资源直接由 Pages 返回
# （可省去 Functions 调用次数；不含此文件时所有请求都会先过 Function）
ROUTES = """\
{
  "version": 1,
  "include": ["/api/*"],
  "exclude": []
}
"""


def write_meta(out: str) -> None:
    with open(os.path.join(out, "_headers"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(HEADERS)
    with open(os.path.join(out, "_routes.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(ROUTES)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=r"..\genshin-album-work\raw")
    ap.add_argument("--out", default="public")
    args = ap.parse_args()

    src = os.path.abspath(args.src)
    out = os.path.abspath(args.out)
    if not os.path.isdir(src):
        print(f"source not found: {src}", file=sys.stderr)
        return 1
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out, exist_ok=True)

    # 1. copy the mirrored site files
    for name in (
        "index.html",
        "vendors_38048183b28e0cc030b8.js",
        "styles_de92136fee4030beba4a.js",
        "index_2c14f552f731a92bda4b.js",
        "styles_c67fd968c4d2f85bfcee.css",
    ):
        shutil.copy2(os.path.join(src, name), os.path.join(out, name))

    for name in ("images", "medias"):
        shutil.copytree(os.path.join(src, name), os.path.join(out, name))

    shutil.copytree(os.path.join(src, "vendor"), os.path.join(out, "vendor"))
    # the mirror bookkeeping file is not part of the site
    social_map = os.path.join(out, "vendor", "social", "map.json")
    if os.path.exists(social_map):
        os.remove(social_map)

    # 2. local i18n / fonts / entry art
    loc = os.path.join(src, "local")
    mi18n_dir = os.path.join(out, "assets", "mi18n")

    def put_mi18n(biz: str, key: str, filename: str) -> None:
        dst = os.path.join(mi18n_dir, biz, key, filename)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(loc, filename), dst)

    put_mi18n("hk4e_cn", "m20261105hy3hzacc1s", "m20261105hy3hzacc1s-zh-cn.json")
    put_mi18n("plat_cn", "m20230926hy56fos3r4", "m20230926hy56fos3r4-zh-cn.json")
    put_mi18n("plat_cn", "m05302259261621", "m05302259261621-zh-cn.json")
    put_mi18n("plat_cn", "m10081518461181", "m10081518461181-zh-cn.json")

    font_out = os.path.join(out, "assets", "font_generate")
    os.makedirs(font_out, exist_ok=True)
    shutil.copy2(
        os.path.join(loc, "6ad1f05aeec18d003d58185c.fontConfig.json"),
        os.path.join(font_out, "6ad1f05aeec18d003d58185c.fontConfig.json"),
    )
    fonts_src = os.path.join(loc, "fonts")
    for name in sorted(os.listdir(fonts_src)):
        p = os.path.join(fonts_src, name)
        if os.path.isfile(p):
            shutil.copy2(p, os.path.join(font_out, name))

    entry_out = os.path.join(out, "assets", "entry")
    os.makedirs(entry_out, exist_ok=True)
    for name in sorted(os.listdir(os.path.join(loc, "entry"))):
        shutil.copy2(os.path.join(loc, "entry", name), os.path.join(entry_out, name))

    # browser tips art
    bt = os.path.join(out, "assets", "browser-tips")
    os.makedirs(bt, exist_ok=True)
    for name in (
        "bt_4ece9cd4c7fe131969d620c6865faf18_7149847431742150992.jpg",
        "bt_80d5e470dd78e2ab0c918956aa4cabb9_1685143104421376695.png",
        "bt_92ceafa0fa727a7dcf05a6d84a07e805_8506962791496567204.png",
    ):
        s = os.path.join(entry_out, name)
        if os.path.exists(s):
            shutil.move(s, os.path.join(bt, name))

    os.makedirs(os.path.join(out, "assets", "icon"), exist_ok=True)
    os.makedirs(os.path.join(out, "assets", "og"), exist_ok=True)
    shutil.copy2(os.path.join(src, "vendor", "site", "favicon.ico"),
                 os.path.join(out, "assets", "icon", "favicon.ico"))
    shutil.copy2(os.path.join(src, "vendor", "site", "icon.png"),
                 os.path.join(out, "assets", "icon", "icon.png"))
    shutil.copy2(os.path.join(loc, "entry", "share-cover.png"),
                 os.path.join(out, "assets", "og", "share-cover.png"))

    # 2b. chapter reading data captured from the logged-in event API
    #     (assets-src/ holds the mirrored pages + their localised JSON snapshot)
    assets_src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets-src")
    chapters_src = os.path.join(assets_src, "chapters")
    if os.path.isdir(chapters_src):
        shutil.copytree(chapters_src, os.path.join(out, "assets", "chapters"))
    data_src = os.path.join(assets_src, "data")
    if os.path.isdir(data_src):
        shutil.copytree(data_src, os.path.join(out, "assets", "data"))

    # 3. strip analytics bootstrap from index.html
    index_path = os.path.join(out, "index.html")
    with open(index_path, "r", encoding="utf-8", errors="surrogateescape") as fh:
        html = fh.read()
    html = clean_index(html)
    with open(index_path, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
        fh.write(html)

    # 4. rewrite URL references in every text asset
    global SOCIAL_MAP
    SOCIAL_MAP = load_social_map(src)
    changed = []
    for root, _dirs, files in os.walk(out):
        for name in files:
            if name.endswith((".html", ".js", ".css", ".json")):
                p = os.path.join(root, name)
                if rewrite_file(p):
                    changed.append(os.path.relpath(p, out))

    # 5. browser-tips artwork paths inside its json
    bt_json = os.path.join(mi18n_dir, "plat_cn", "m10081518461181", "m10081518461181-zh-cn.json")
    with open(bt_json, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    data["bg"] = "/assets/browser-tips/bt_4ece9cd4c7fe131969d620c6865faf18_7149847431742150992.jpg"
    data["logo"] = "/assets/browser-tips/bt_80d5e470dd78e2ab0c918956aa4cabb9_1685143104421376695.png"
    data["slogan"] = "/assets/browser-tips/bt_92ceafa0fa727a7dcf05a6d84a07e805_8506962791496567204.png"
    with open(bt_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)

    # 5b. the main i18n bundle points at artwork that used to live on fastcdn.
    #     Repoint those to the mirrored copy under /assets/entry.
    main_i18n = os.path.join(mi18n_dir, "hk4e_cn", "m20261105hy3hzacc1s",
                             "m20261105hy3hzacc1s-zh-cn.json")
    with open(main_i18n, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    for key, value in list(data.items()):
        if isinstance(value, str) and "/assets/mi18n/" in value and "/upload/" in value:
            data[key] = "/assets/entry/" + value.rsplit("/", 1)[-1]
    with open(main_i18n, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)

    # 6. analytics stub
    stub = """/* Local no-op replacement for the miHoYo h5log analytics SDK. */
(function (global) {
  if (global.miHoYoH5log) return;
  function logger() {
    return {
      setCommonInfo: function () {},
      error: function () {},
      warn: function () {},
      info: function () {},
      log: function () {},
      track: function () {},
      send: function () {}
    };
  }
  global.miHoYoH5log = { create: logger, version: "local-stub" };
})(typeof window !== "undefined" ? window : this);
"""
    with open(os.path.join(out, "vendor", "dora", "mihoyo-h5log.stub.js"), "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write(stub)

    write_meta(out)

    # 7. remove the mihoyo passport login gate
    #    The page is a static mirror, so the .mihoyo.com login cookie can never
    #    exist on the Pages domain. Make the state machine consider the visitor
    #    logged in instead of opening the (unusable) passport dialog.
    login_patched = False
    for name in os.listdir(out):
        if not (name.startswith("styles_") and name.endswith(".js")):
            continue
        p = os.path.join(out, name)
        with open(p, "r", encoding="utf-8", errors="surrogateescape") as fh:
            code = fh.read()
        old = "checkLogin:function(){return t.$accountRoleUtil.checkLogin()}"
        if old in code:
            code = code.replace(old, "checkLogin:function(){return!0}")
            with open(p, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
                fh.write(code)
            login_patched = True

    # also hide the login entry in the top bar
    with open(index_path, "r", encoding="utf-8", errors="surrogateescape") as fh:
        html = fh.read()
    if "mihoyo-account-role__login" not in html:
        html = html.replace(
            "</head>",
            "<style>"
            ".mihoyo-account-role__login,.mihoyo-account-role__login-wrap,"
            ".mihoyo-account-role__underline{display:none!important}"
            "</style></head>",
            1,
        )
        with open(index_path, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
            fh.write(html)

    print(f"login gate removed: {login_patched}")

    print(f"built {out}")
    print(f"rewrote {len(changed)} files")
    total = 0
    for root, _dirs, files in os.walk(out):
        total += sum(os.path.getsize(os.path.join(root, f)) for f in files)
    print(f"total size: {total / 1024 / 1024:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
