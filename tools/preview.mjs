#!/usr/bin/env node
/**
 * Tiny local preview server that mimics the deployed Cloudflare Pages setup:
 *  - serves files from ./public
 *  - proxies /api/* to https://act-hk4e-api.mihoyo.com/event/e20261204album/*
 *
 * Usage: node tools/preview.mjs [port]
 * (Set HTTPS_PROXY / HTTP_PROXY when the network requires a proxy.)
 */
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "public");
const port = Number(process.argv[2] || 8788);
const UPSTREAM = "https://act-hk4e-api.mihoyo.com/event/e20261204album";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".webp": "image/webp",
  ".gif": "image/gif",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".mp3": "audio/mpeg",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
};

/** 未登录时的兜底数据（与 functions/api/[[path]].js 保持一致） */
const FALLBACK = {
  index: {
    retcode: 0,
    message: "OK",
    data: {
      entries: { bookshelf: true, notifications: true },
      permissions: { bookshelf: true, notifications: true },
    },
  },
  "chapter/list": { retcode: 0, message: "OK", data: { chapters: [] } },
};

async function proxy(req, res, url) {
  const apiPath = url.pathname.replace(/^\/api\/?/, "");
  const target = `${UPSTREAM}/${apiPath}${url.search}`;
  const headers = {
    accept: req.headers.accept || "*/*",
    "accept-language": req.headers["accept-language"] || "zh-CN,zh;q=0.9",
    "user-agent": req.headers["user-agent"] || "local-preview",
    origin: "https://act.mihoyo.com",
    referer: "https://act.mihoyo.com/ys/event/e20261204album/index.html",
  };
  if (req.headers.cookie) headers.cookie = req.headers.cookie;
  const fallback = FALLBACK[apiPath];
  try {
    const upstream = await fetch(target, { method: req.method, headers });
    const text = await upstream.text();
    if (fallback) {
      try {
        const json = JSON.parse(text);
        if (!json || json.retcode !== 0) {
          res.writeHead(200, {
            "content-type": "application/json; charset=utf-8",
            "cache-control": "no-store",
          });
          res.end(JSON.stringify(fallback));
          return;
        }
      } catch (e) {
        /* keep upstream body */
      }
    }
    res.writeHead(upstream.status, {
      "content-type": upstream.headers.get("content-type") || "application/json; charset=utf-8",
      "access-control-allow-origin": "*",
      "cache-control": "no-store",
    });
    res.end(text);
  } catch (err) {
    if (fallback) {
      res.writeHead(200, {
        "content-type": "application/json; charset=utf-8",
        "cache-control": "no-store",
      });
      res.end(JSON.stringify(fallback));
      return;
    }
    res.writeHead(502, { "content-type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ retcode: -1, message: String(err), data: null }));
  }
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  if (url.pathname.startsWith("/api/")) {
    await proxy(req, res, url);
    return;
  }
  let file = path.join(root, decodeURIComponent(url.pathname));
  if (!file.startsWith(root)) {
    res.writeHead(403).end();
    return;
  }
  if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, "index.html");
  if (!fs.existsSync(file)) {
    // single-page fallback
    file = path.join(root, "index.html");
  }
  const ext = path.extname(file).toLowerCase();
  res.writeHead(200, {
    "content-type": MIME[ext] || "application/octet-stream",
    "cache-control": "no-store",
  });
  fs.createReadStream(file).pipe(res);
});

server.listen(port, "127.0.0.1", () => {
  console.log(`preview: http://127.0.0.1:${port}/`);
});
