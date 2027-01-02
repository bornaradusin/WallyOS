// WallyOS robot count. Robots on WallyOS send a ping up to three times a day (counted once a day): their version, a country (Cloudflare's
// lookup of the connection, or the robot's time zone as a fallback), and an anonymous code that changes every day (from WallyOS 1.4.0 it includes a secret that never leaves the robot, so it can't be turned back into
// the robot's serial and can't be linked to the next day's code). Nothing else is kept: no names,
// serials or IP addresses. Addresses are only used as salted hashes for the day, to limit how many
// robots one internet connection can add, and those rows are deleted after two days.
//
// POST /v1/ping       {"v":"1.3.2","c":"IE","id":"<16 hex>"}
// GET  /v1/data.json  daily totals and country names for the public page (no numbers per country)
// GET  /v1/map.json   the world map for the public page
// GET  /v1/card.svg   a summary picture for the README

const MAX_PER_IP = 100;          // robots one connection can add per day
const LATE_MINUTES = 2;          // just after midnight: a code already counted yesterday is a late retry, not a new robot
const KEEP_DAYS = 365;         // daily totals, for the history chart

import { MAP, MAP_W } from "./map.js";
import { everyFiveMinutes } from "./discord.js";

const COUNTRY = new Intl.DisplayNames(["en"], { type: "region" });

const json = (data, status = 200, extra = {}) =>
  new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json", "access-control-allow-origin": "*", ...extra },
  });

const today = () => new Date().toISOString().slice(0, 10);
const dayBefore = (d, n = 1) => new Date(Date.parse(d) - n * 86400000).toISOString().slice(0, 10);

async function sha256hex(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function ping(request, env) {
  let body;
  try {
    body = await request.json();
  } catch {
    return json({ ok: false }, 400);
  }
  const v = String(body.v || "");
  // The country comes from Cloudflare's lookup of the connection (more accurate than a time zone: Ireland and
  // the UK share one); the robot's own guess is only used if Cloudflare has none. The address isn't stored.
  const cf = request.cf && request.cf.country;
  const c = String(cf && cf !== "XX" && cf !== "T1" ? cf : body.c || "??").toUpperCase();
  const id = String(body.id || "").toLowerCase();
  if (!/^\d+\.\d+\.\d+$/.test(v) || !/^([A-Z]{2}|\?\?)$/.test(c) || !/^[0-9a-f]{16}$/.test(id))
    return json({ ok: false }, 400);

  const day = today();
  // A retry made just before midnight can land just after it, still with yesterday's code; the robot's first report
  // of the new day, with the new code, comes a few minutes later. Don't count yesterday's code as a new robot today.
  const mins = Math.floor((Date.now() % 86400000) / 60000);
  if (mins < LATE_MINUTES) {
    const late = await env.DB.prepare("SELECT 1 FROM seen WHERE day = ? AND id = ?").bind(dayBefore(day), id).first();
    if (late) return json({ ok: true });
  }
  const ip = request.headers.get("cf-connecting-ip") || "";
  const ipHash = (await sha256hex(env.IP_SALT + "|" + day + "|" + ip)).slice(0, 24);

  // The same robot again the same day (robots ping up to three times a day) still counts once; if it now runs a
  // newer version (it updated since its last ping) or connects from another country, it moves to that row.
  const seen = await env.DB.prepare("SELECT country, version FROM seen WHERE day = ? AND id = ?").bind(day, id).first();
  if (seen) {
    if (seen.version && (seen.version !== v || seen.country !== c)) {
      await env.DB.batch([
        env.DB.prepare("UPDATE counts SET n = n - 1 WHERE day = ? AND country = ? AND version = ? AND n > 0")
          .bind(day, seen.country, seen.version),
        env.DB.prepare("DELETE FROM counts WHERE day = ? AND country = ? AND version = ? AND n <= 0")
          .bind(day, seen.country, seen.version),
        env.DB.prepare(
          "INSERT INTO counts (day, country, version, n) VALUES (?, ?, ?, 1) " +
            "ON CONFLICT (day, country, version) DO UPDATE SET n = n + 1"
        ).bind(day, c, v),
        env.DB.prepare("UPDATE seen SET country = ?, version = ? WHERE day = ? AND id = ?").bind(c, v, day, id),
      ]);
    }
    return json({ ok: true });
  }

  // One connection adds at most MAX_PER_IP robots a day.
  const row = await env.DB.prepare("SELECT n FROM ips WHERE day = ? AND ip = ?").bind(day, ipHash).first();
  if (row && row.n >= MAX_PER_IP) return json({ ok: true });

  await env.DB.batch([
    env.DB.prepare("INSERT INTO seen (day, id, country, version) VALUES (?, ?, ?, ?)").bind(day, id, c, v),
    env.DB.prepare(
      "INSERT INTO ips (day, ip, n) VALUES (?, ?, 1) ON CONFLICT (day, ip) DO UPDATE SET n = n + 1"
    ).bind(day, ipHash),
    env.DB.prepare(
      "INSERT INTO counts (day, country, version, n) VALUES (?, ?, ?, 1) " +
        "ON CONFLICT (day, country, version) DO UPDATE SET n = n + 1"
    ).bind(day, c, v),
  ]);
  return json({ ok: true });
}

// The numbers for the public page and the README picture: the last full day (UTC), so the count doesn't start again every
// morning; today's so far comes apart. Countries only come with a step for the map (0: 1-2 robots, 1: 3-9, 2: 10 or more),
// never with their number: one robot would stand out.
async function summary(env) {
  const day = today(), last = dayBefore(day);
  const { results } = await env.DB.prepare(
    "SELECT day, country, SUM(n) AS n FROM counts WHERE day >= ? GROUP BY day, country ORDER BY day"
  ).bind(dayBefore(day, 29)).all();
  const totals = new Map();
  for (const r of results) totals.set(r.day, (totals.get(r.day) || 0) + r.n);
  const countries = results
    .filter((r) => r.day === last && r.country !== "??" && r.n > 0)
    .map(({ country: c, n }) => ({ code: c, name: COUNTRY.of(c) || c, step: n < 3 ? 0 : n < 10 ? 1 : 2 }))
    .sort((a, b) => a.name.localeCompare(b.name));
  return {
    robots: totals.get(last) || 0,
    countries,
    days: [...totals].filter(([d]) => d < day).map(([date, total]) => ({ date, total })),
    today: { date: day, total: totals.get(day) || 0 },
  };
}

async function data(env) {
  return json(await summary(env), 200, { "cache-control": "public, max-age=300" });
}

// A picture of the count for the README (GitHub shows images, not scripts). Links to the full page.
// The same look as the count page (../../site/count/index.html).
async function card(env) {
  const s = await summary(env);
  const W = 1000, H = 700, bg = "#14110b", gold = "#f2b233", text = "#f3ead7", muted = "#b8a888";
  const steps = ["#96691d", "#c48e28", gold];
  const nr = s.robots, nc = s.countries.length;
  const o = [];
  const t = (x, y, size, fill, str, extra = "") =>
    o.push(`<text x="${x}" y="${y}" text-anchor="middle" font-size="${size}" fill="${fill}" ${extra}>${str}</text>`);
  o.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${nr} robots in ${nc} countries run WallyOS" font-family="-apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif">`);
  o.push(`<rect width="${W}" height="${H}" rx="14" fill="${bg}"/>`);
  const big = (n) => `<tspan font-size="54" fill="${gold}">${n}</tspan>`;
  t(W / 2, 72, 36, text, `${big(nr)} robot${nr === 1 ? "" : "s"} in ${big(nc)} countr${nc === 1 ? "y" : "ies"} run${nr === 1 ? "s" : ""} WallyOS`, 'font-weight="700"');

  const step = new Map(s.countries.map((c) => [c.code, c.step]));
  const k = 1.5;
  o.push(`<g transform="translate(${(W - MAP_W * k) / 2},100) scale(${k})">`);
  for (const [c, d] of MAP) o.push(`<path d="${d}" fill="${step.has(c) ? steps[step.get(c)] : "#2a2416"}" stroke="${bg}" stroke-width="0.4"/>`);
  o.push("</g>");

  // one bar a day, today (still counting) in a darker yellow
  t(W / 2, 530, 17, text, "Robots per day", 'font-weight="600"');
  const bars = [...s.days, { ...s.today, now: true }];
  const left = 120, width = W - 2 * left, base = 664, high = 96, w = width / bars.length, bw = Math.min(44, w * 0.7);
  const top = Math.max(1, ...bars.map((d) => d.total)), every = Math.ceil(bars.length / 15);
  const short = (d) => new Date(d + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
  bars.forEach((d, i) => {
    const x = (left + i * w + w / 2).toFixed(1), h = Math.max(2, (d.total / top) * high);
    o.push(`<rect x="${(x - bw / 2).toFixed(1)}" y="${(base - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" rx="3" fill="${d.now ? "#8f691e" : gold}"/>`);
    if ((bars.length - 1 - i) % every) return;
    t(x, (base - h - 7).toFixed(1), 14, d.now ? muted : text, d.total);
    t(x, base + 20, 12.5, muted, d.now ? "So far" : short(d.date));
  });

  o.push("</svg>");
  return new Response(o.join(""), {
    headers: {
      "content-type": "image/svg+xml; charset=utf-8",
      "cache-control": "no-cache, max-age=0",
      "access-control-allow-origin": "*",
    },
  });
}

// Discord posts (src/discord.js): new releases every five minutes.
// This must be the same text as the cron in wrangler.toml.
const STATUS_CRON = "*/5 * * * *";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS")
      return new Response(null, {
        headers: {
          "access-control-allow-origin": "*",
          "access-control-allow-methods": "GET, POST",
          "access-control-allow-headers": "content-type",
        },
      });
    if (url.pathname === "/v1/ping" && request.method === "POST") return ping(request, env);
    if (url.pathname === "/v1/data.json" && request.method === "GET") return data(env);
    if (url.pathname === "/v1/map.json" && request.method === "GET") return json(MAP.map(([c, d]) => [c, d]), 200, { "cache-control": "public, max-age=86400" });
    if (url.pathname === "/v1/card.svg" && request.method === "GET") return card(env);
    return json({ ok: false }, 404);
  },

  // Every five minutes: Discord releases. Each night: the per-day robot codes
  // and address hashes are deleted after two days, and the daily totals after KEEP_DAYS.
  async scheduled(event, env) {
    if (event.cron === STATUS_CRON) return everyFiveMinutes(event, env);
    const keep = dayBefore(today(), 1);
    await env.DB.batch([
      env.DB.prepare("DELETE FROM seen WHERE day < ?").bind(keep),
      env.DB.prepare("DELETE FROM ips WHERE day < ?").bind(keep),
      env.DB.prepare("DELETE FROM counts WHERE day < ?").bind(dayBefore(today(), KEEP_DAYS)),
    ]);
  },
};
