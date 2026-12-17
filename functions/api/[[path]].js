/**
 * Cloudflare Pages Function: /api/*
 *
 * 原活动页由 act.mihoyo.com 提供，接口位于
 * https://act-hk4e-api.mihoyo.com/event/e20261204album/*。
 * 镜像站部署到 Pages 域名后，通过这个同源代理保持原来的请求路径，
 * 浏览器不再需要跨域访问米哈游接口。
 *
 * 说明：活动接口需要米哈游通行证登录态，而登录 cookie 只能由
 * *.mihoyo.com 域写入。因此未登录时上游固定返回 retcode -100，
 * 这里会回退到一份最小可用数据，保证页面可以正常浏览。
 */

const UPSTREAM = "https://act-hk4e-api.mihoyo.com/event/e20261204album";

/** 未登录时的兜底数据（仅保留首页入口，书廊为空） */
const FALLBACK = {
  index: {
    retcode: 0,
    message: "OK",
    data: {
      entries: { bookshelf: true, notifications: true },
      permissions: { bookshelf: true, notifications: true },
    },
  },
  "chapter/list": {
    retcode: 0,
    message: "OK",
    data: { chapters: [] },
  },
};

function fallbackFor(path) {
  return Object.prototype.hasOwnProperty.call(FALLBACK, path) ? FALLBACK[path] : null;
}

export async function onRequest(context) {
  const { request, params } = context;
  const path = Array.isArray(params.path) ? params.path.join("/") : params.path || "";
  const url = new URL(request.url);
  const target = `${UPSTREAM}/${path}${url.search}`;

  const headers = new Headers();
  for (const name of [
    "accept",
    "accept-language",
    "content-type",
    "cookie",
    "origin",
    "referer",
    "user-agent",
  ]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  // 伪装成官方活动页发出的请求
  headers.set("origin", "https://act.mihoyo.com");
  headers.set("referer", "https://act.mihoyo.com/ys/event/e20261204album/index.html");

  const init = { method: request.method, headers, redirect: "manual" };
  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = await request.arrayBuffer();
  }

  let upstream;
  try {
    upstream = await fetch(target, init);
  } catch (err) {
    const fb = fallbackFor(path);
    if (fb) {
      return new Response(JSON.stringify(fb), {
        status: 200,
        headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
      });
    }
    return new Response(JSON.stringify({ retcode: -1, message: String(err), data: null }), {
      status: 502,
      headers: { "content-type": "application/json; charset=utf-8" },
    });
  }

  const body = await upstream.arrayBuffer();

  // 未登录（-100）或接口异常时回退到本地兜底数据
  if (upstream.status !== 200 || !path.startsWith("content")) {
    const fb = fallbackFor(path);
    if (fb) {
      try {
        const json = JSON.parse(new TextDecoder().decode(body));
        if (json && json.retcode !== 0) {
          return new Response(JSON.stringify(fb), {
            status: 200,
            headers: {
              "content-type": "application/json; charset=utf-8",
              "cache-control": "no-store",
            },
          });
        }
      } catch (e) {
        /* 非 JSON，原样返回 */
      }
    }
  }

  const responseHeaders = new Headers(upstream.headers);
  responseHeaders.delete("content-encoding");
  responseHeaders.delete("content-length");
  responseHeaders.delete("transfer-encoding");
  responseHeaders.delete("set-cookie");
  responseHeaders.set("access-control-allow-origin", "*");
  responseHeaders.set("cache-control", "no-store");

  return new Response(body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: responseHeaders,
  });
}
