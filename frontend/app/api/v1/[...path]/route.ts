import type { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

const API_BASE = process.env.API_BASE ?? "http://127.0.0.1:8000";
const FORWARD_REQUEST_HEADERS = ["accept", "content-type", "if-none-match"];
const FORWARD_RESPONSE_HEADERS = ["content-type", "content-disposition", "cache-control", "etag"];

async function proxy(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  const { path } = await ctx.params;
  const target = new URL(`/api/v1/${path.map(encodeURIComponent).join("/")}${req.nextUrl.search}`, API_BASE);
  const headers = new Headers();
  for (const name of FORWARD_REQUEST_HEADERS) {
    const value = req.headers.get(name);
    if (value) headers.set(name, value);
  }
  const init: RequestInit = { method: req.method, headers, redirect: "manual", cache: "no-store" };
  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = await req.arrayBuffer();
  }
  try {
    const upstream = await fetch(target, init);
    const outHeaders = new Headers();
    for (const name of FORWARD_RESPONSE_HEADERS) {
      const value = upstream.headers.get(name);
      if (value) outHeaders.set(name, value);
    }
    return new Response(upstream.body, { status: upstream.status, headers: outHeaders });
  } catch {
    return Response.json(
      { error: "upstream_unavailable", detail: "The BhuVistara API is not reachable.", guardrail: { banner: null, warnings: [], abstained: false } },
      { status: 502 },
    );
  }
}

export { proxy as GET, proxy as POST };
