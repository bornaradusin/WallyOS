// WallyOS downloads over plain http, for robots: a robot's update download (BLE "ota-start") only
// works with http addresses, and GitHub release downloads are https. Nothing is stored here except our
// copy of the community unlock (Unlock-Prod.ota from websetup.skittle.dev by Froggitti and kercre123),
// kept in KV as 20 MB pieces. WallyOS files are streamed straight from the GitHub releases.
//
// GET /latest.json               newest WallyOS: version, size, sha256, robot software version, http URLs
// GET /wallyos/latest.ota        newest WallyOS release's wallyos-*.ota
// GET /wallyos/<x.y.z>.ota       a specific release
// GET /unlock/Unlock-Prod.ota    our copy of the unlock
// GET /unlock/check              is websetup.skittle.dev's copy reachable? (the setup page tries it first)
// Range requests are passed through. HEAD works on every file.

const REPO = "bornaradusin/WallyOS";
const GH = `https://github.com/${REPO}`;
const FROGGITTI_UNLOCK = "http://websetup.skittle.dev/static/firmware/utility/Unlock-Prod.ota";

// our unlock copy: KV keys unlock-prod/0..8, 20 MiB each (the last is shorter)
const UNLOCK = {
  size: 175349760,
  sha256: "0765574a6f3a9b65ff2d3d4181f9fc0eea800c810468f480e8b822b73d38110b",
  piece: 20 * 1024 * 1024,
  key: (i) => `unlock-prod/${i}`,
};

const CORS = { "access-control-allow-origin": "*" };
const PASS = ["content-length", "content-range", "accept-ranges", "etag", "last-modified"];
const UA = { "user-agent": "wallyos-dl" };

const json = (data, status = 200, maxAge = 300) =>
  new Response(JSON.stringify(data, null, 1), {
    status,
    headers: { "content-type": "application/json", "cache-control": `public, max-age=${maxAge}`, ...CORS },
  });
const text = (t, status) => new Response(t + "\n", { status, headers: { "content-type": "text/plain", ...CORS } });

// small per-isolate caches, so busy hours don't hit GitHub for every request
const memo = new Map();
async function cached(key, ttlMs, fn) {
  const hit = memo.get(key);
  if (hit && Date.now() - hit.at < ttlMs) return hit.value;
  const value = await fn();
  memo.set(key, { at: Date.now(), value });
  return value;
}

// newest published WallyOS version, from the releases/latest redirect (no API rate limit)
async function latestVersion() {
  return cached("latest", 5 * 60e3, async () => {
    const r = await fetch(`${GH}/releases/latest`, { redirect: "manual", headers: UA });
    const m = (r.headers.get("location") || "").match(/\/releases\/tag\/v(\d+\.\d+\.\d+)$/);
    if (!m) throw new Error("no WallyOS release found");
    return m[1];
  });
}

const assetURL = (v) => `${GH}/releases/download/v${v}/wallyos-${v}.ota`;

// version, size, sha256 (from SHA256SUMS) and the robot software version (manifest.ini, the first file in the OTA)
async function releaseInfo(v) {
  return cached("info:" + v, 30 * 60e3, async () => {
    const [sums, head, start] = await Promise.all([
      fetch(`${GH}/releases/download/v${v}/SHA256SUMS`, { headers: UA }).then((r) => (r.ok ? r.text() : "")),
      fetch(assetURL(v), { method: "HEAD", headers: UA }),
      fetch(assetURL(v), { headers: { range: "bytes=0-8191", ...UA } }).then((r) => (r.ok ? r.arrayBuffer() : null)),
    ]);
    if (!head.ok) throw new Error(`WallyOS ${v} has no .ota file`);
    const line = sums.split("\n").find((l) => l.trim().endsWith(`wallyos-${v}.ota`)) || "";
    const sha = (line.match(/^[0-9a-f]{64}/) || [""])[0];
    let robot = "";
    if (start) {
      const t = new TextDecoder("latin1").decode(start);
      robot = (t.match(/update_version=(\S+)/) || ["", ""])[1];
    }
    return {
      version: v,
      asset: `wallyos-${v}.ota`,
      size: Number(head.headers.get("content-length")) || 0,
      sha256: sha,
      robot_version: robot,
    };
  });
}

// stream a GitHub release asset, passing Range through
async function streamGitHub(request, url, name) {
  const headers = { ...UA };
  const range = request.headers.get("range");
  if (range) headers.range = range;
  const r = await fetch(url, { method: request.method === "HEAD" ? "HEAD" : "GET", headers });
  if (r.status === 404) return text("not found", 404);
  if (!r.ok && r.status !== 416) return text("GitHub returned " + r.status, 502);
  const out = new Headers({ "content-type": "application/octet-stream", "content-disposition": `attachment; filename="${name}"`, ...CORS });
  for (const h of PASS) if (r.headers.get(h)) out.set(h, r.headers.get(h));
  out.set("accept-ranges", "bytes");
  return new Response(request.method === "HEAD" ? null : r.body, { status: r.status, headers: out });
}

// bytes=a-b, bytes=a-, bytes=-n -> [start, end] (inclusive), null = whole file, false = can't be served
function parseRange(h, size) {
  if (!h) return null;
  const m = h.match(/^bytes=(\d*)-(\d*)$/);
  if (!m || (m[1] === "" && m[2] === "")) return false;
  let start, end;
  if (m[1] === "") {
    start = Math.max(0, size - Number(m[2]));
    end = size - 1;
  } else {
    start = Number(m[1]);
    end = m[2] === "" ? size - 1 : Math.min(Number(m[2]), size - 1);
  }
  return start <= end && start < size ? [start, end] : false;
}

// our unlock copy from KV: whole pieces are piped through untouched, only the ends of a range are cut
async function serveUnlock(request, env) {
  const size = UNLOCK.size;
  const range = parseRange(request.headers.get("range"), size);
  const base = {
    "content-type": "application/octet-stream",
    "content-disposition": 'attachment; filename="Unlock-Prod.ota"',
    "accept-ranges": "bytes",
    etag: `"${UNLOCK.sha256}"`,
    ...CORS,
  };
  if (range === false) return new Response(null, { status: 416, headers: { ...base, "content-range": `bytes */${size}` } });
  const [start, end] = range || [0, size - 1];
  const headers = { ...base, "content-length": String(end - start + 1) };
  if (range) headers["content-range"] = `bytes ${start}-${end}/${size}`;
  const status = range ? 206 : 200;
  if (request.method === "HEAD") return new Response(null, { status, headers });

  const { readable, writable } = new FixedLengthStream(end - start + 1);
  pump(env, start, end, writable); // not awaited: the response streams while the pieces are read
  return new Response(readable, { status, headers });
}

async function pump(env, start, end, writable) {
  const P = UNLOCK.piece;
  try {
    for (let i = Math.floor(start / P); i <= Math.floor(end / P); i++) {
      const pieceStart = i * P;
      const pieceLen = Math.min(P, UNLOCK.size - pieceStart);
      const a = Math.max(start, pieceStart) - pieceStart;
      const b = Math.min(end, pieceStart + pieceLen - 1) - pieceStart;
      if (a === 0 && b === pieceLen - 1) {
        const s = await env.FILES.get(UNLOCK.key(i), "stream");
        if (!s) throw new Error("missing piece " + i);
        await s.pipeTo(writable, { preventClose: true });
      } else {
        const buf = await env.FILES.get(UNLOCK.key(i), "arrayBuffer");
        if (!buf) throw new Error("missing piece " + i);
        const w = writable.getWriter();
        await w.write(new Uint8Array(buf, a, b - a + 1));
        w.releaseLock();
      }
    }
    await writable.close();
  } catch (e) {
    await writable.abort(e).catch(() => {});
  }
}

// is the original unlock (websetup.skittle.dev) reachable and the same size? Checked at most every 5 minutes.
async function froggittiOK() {
  return cached("froggitti", 5 * 60e3, async () => {
    try {
      const r = await fetch(FROGGITTI_UNLOCK, { method: "HEAD", headers: UA, signal: AbortSignal.timeout(8000) });
      return r.ok && Number(r.headers.get("content-length")) > 1e6;
    } catch {
      return false;
    }
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const self = `http://${url.host}`;
    const p = url.pathname;

    if (request.method === "OPTIONS") {
      return new Response(null, { headers: { ...CORS, "access-control-allow-methods": "GET, HEAD", "access-control-allow-headers": "range" } });
    }
    if (request.method !== "GET" && request.method !== "HEAD") return text("use GET", 405);

    try {
      if (p === "/latest.json") {
        const info = await releaseInfo(await latestVersion());
        return json({
          ...info,
          url: `${self}/wallyos/${info.version}.ota`,
          latest_url: `${self}/wallyos/latest.ota`,
          unlock: { size: UNLOCK.size, sha256: UNLOCK.sha256, urls: [FROGGITTI_UNLOCK, `${self}/unlock/Unlock-Prod.ota`] },
        });
      }
      if (p === "/wallyos/latest.ota") {
        const v = await latestVersion();
        return streamGitHub(request, assetURL(v), `wallyos-${v}.ota`);
      }
      const m = p.match(/^\/wallyos\/(\d+\.\d+\.\d+)\.ota$/);
      if (m) return streamGitHub(request, assetURL(m[1]), `wallyos-${m[1]}.ota`);
      if (p === "/unlock/Unlock-Prod.ota") return serveUnlock(request, env);
      if (p === "/unlock/check") return json({ froggitti: await froggittiOK() }, 200, 60);
      if (p === "/") {
        return text(
          "WallyOS downloads for robots (plain http). /latest.json, /wallyos/latest.ota, /wallyos/<version>.ota, /unlock/Unlock-Prod.ota\n" +
            "Source and releases: " + GH,
          200
        );
      }
      return text("not found", 404);
    } catch (e) {
      return text("error: " + e.message, 502);
    }
  },
};
