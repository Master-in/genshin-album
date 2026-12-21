/**
 * Cloudflare Pages Function: /api/*
 *
 * 原活动页由 act.mihoyo.com 提供，接口位于
 * https://act-hk4e-api.mihoyo.com/event/e20261204album/*。
 * 镜像站部署到 Pages 域名后，通过这个同源代理保持原来的请求路径。
 *
 * 数据策略：
 *  1. 优先返回随站点一起部署的本地数据快照（/assets/data/*.json）。
 *     这样即使不登录、官方接口下线，页面也能完整浏览「旅行者篇」「派蒙篇」。
 *  2. 本地没有快照的路径，再回退到官方接口（保持原行为）。
 */

const UPSTREAM = "https://act-hk4e-api.mihoyo.com/event/e20261204album";

const LOCAL_SNAPSHOTS = {
  index: "index.json",
  "chapter/list": "chapters.json",
};

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
    },
  });
}

async function localSnapshot(context, path, url) {
  const file = LOCAL_SNAPSHOTS[path];
  if (!file) return null;
  const assetUrl = new URL(`/assets/data/${file}`, url.origin);
  const asset = await context.env.ASSETS.fetch(new Request(assetUrl, { method: "GET" }));
  if (!asset.ok) return null;
  return asset;
}

export async function onRequest(context) {
  const { request, params } = context;
  const path = Array.isArray(params.path) ? params.path.join("/") : params.path || "";
  const url = new URL(request.url);

  // 1. 本地数据快照优先
  if (request.method === "GET" && LOCAL_SNAPSHOTS[path]) {
    const snapshot = await localSnapshot(context, path, url);
    if (snapshot) {
      const headers = new Headers(snapshot.headers);
      headers.set("cache-control", "no-store");
      headers.set("access-control-allow-origin", "*");
      return new Response(snapshot.body, { status: 200, headers });
    }
  }

  // 2. 回退到官方接口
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
  headers.set("origin", "https://act.mihoyo.com");
  headers.set("referer", "https://act.mihoyo.com/ys/event/e20261204album/index.html");

  const init = { method: request.method, headers, redirect: "manual" };
  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = await request.arrayBuffer();
  }

  try {
    const upstream = await fetch(target, init);
    const body = await upstream.arrayBuffer();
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
  } catch (err) {
    return json({ retcode: -1, message: String(err), data: null }, 502);
  }
}
