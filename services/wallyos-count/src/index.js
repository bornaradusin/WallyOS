// WallyOS robot count. Robots on WallyOS send a ping up to three times a day (counted once a day): their version, a country (Cloudflare's
// lookup of the connection, or the robot's time zone as a fallback), and an anonymous code that changes every day (from WallyOS 1.4.0 it includes a secret that never leaves the robot, so it can't be turned back into
// the robot's serial and can't be linked to the next day's code). Nothing else is kept: no names,
// serials or IP addresses. Addresses are only used as salted hashes for the day, to limit how many
// robots one internet connection can add, and those rows are deleted after two days.
//
// POST /v1/ping       {"v":"1.3.2","c":"IE","id":"<16 hex>","w":"<16 hex>","m":"<16 hex>"}   (w, m: week and month codes, WallyOS 1.4.7+)
// GET  /v1/data.json  daily totals for the public page
// GET  /v1/card.svg   a summary picture for the README

const MAX_PER_IP = 100;          // robots one connection can add per day
const HOLD_HOURS = 12;         // "robots running WallyOS" keeps yesterday's number until this hour (UTC)
const KEEP_DAYS = 365;         // daily totals, for the history chart

import { MAP, MAP_W } from "./map.js";
import { everyFiveMinutes, weeklySummary } from "./discord.js";

const COUNTRY = new Intl.DisplayNames(["en"], { type: "region" });

const json = (data, status = 200, extra = {}) =>
  new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json", "access-control-allow-origin": "*", ...extra },
  });

const today = () => new Date().toISOString().slice(0, 10);
// The week (from Monday, UTC) and month a moment belongs to; the robot changes its week and month codes at the same moments.
const weekOf = (ms = Date.now()) => String(Math.floor((Math.floor(ms / 86400000) + 3) / 7));
const monthOf = (ms = Date.now()) => new Date(ms).toISOString().slice(0, 7);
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
  // week and month codes (robots before 1.4.7 send none): each robot counts once a week and once a month
  const periodCodes = [];
  for (const [kind, code, period] of [["week", body.w, weekOf()], ["month", body.m, monthOf()]]) {
    const x = String(code || "").toLowerCase();
    if (/^[0-9a-f]{16}$/.test(x)) periodCodes.push(
      env.DB.prepare("INSERT OR IGNORE INTO period_seen (kind, period, id) VALUES (?, ?, ?)").bind(kind, period, x));
  }

  const day = today();
  const ip = request.headers.get("cf-connecting-ip") || "";
  const ipHash = (await sha256hex(env.IP_SALT + "|" + day + "|" + ip)).slice(0, 24);

  // The same robot again the same day (robots ping up to three times a day) still counts once; if it now runs a
  // newer version (it updated since its last ping) or connects from another country, it moves to that row.
  const seen = await env.DB.prepare("SELECT country, version FROM seen WHERE day = ? AND id = ?").bind(day, id).first();
  if (seen) {
    if (periodCodes.length) await env.DB.batch(periodCodes);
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
    ...periodCodes,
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

function dayTotals(rows) {
  const out = { total: 0, countries: {}, versions: {} };
  for (const r of rows) {
    out.total += r.n;
    out.countries[r.country] = (out.countries[r.country] || 0) + r.n;
    out.versions[r.version] = (out.versions[r.version] || 0) + r.n;
  }
  return out;
}

// The one number "robots running WallyOS": every count starts at 0 at midnight and climbs as the robots check in again,
// so yesterday's stays up until HOLD_HOURS, unless today's is higher. Everything else shows today and yesterday as they are.
function running(t, y, hour) {
  return hour < HOLD_HOURS ? Math.max(t.total, y.total) : t.total;
}

async function summary(env) {
  const now = new Date();
  const day = now.toISOString().slice(0, 10);
  const from = dayBefore(day, 365);
  const { results } = await env.DB.prepare(
    "SELECT day, country, version, n FROM counts WHERE day >= ? ORDER BY day"
  ).bind(from).all();

  const byDay = new Map();
  for (const r of results) {
    if (!byDay.has(r.day)) byDay.set(r.day, []);
    byDay.get(r.day).push(r);
  }
  const days = [];
  const raw = [...byDay.keys()].sort();
  for (const d of raw) days.push({ date: d, ...dayTotals(byDay.get(d)) });
  const find = (d) => days.find((x) => x.date === d) || { total: 0, countries: {}, versions: {} };
  const t = find(day);
  const y = find(dayBefore(day));

  const countryInfo = {};
  for (const x of [t, y])
    for (const c of Object.keys(x.countries))
      countryInfo[c] = { name: c === "??" ? "Unknown" : COUNTRY.of(c) || c };

  // "this week" and "this month": different codes since Monday / the 1st
  const period = async (kind, p) =>
    (await env.DB.prepare("SELECT COUNT(*) AS n FROM period_seen WHERE kind = ? AND period = ?").bind(kind, p).first()).n;
  // countries: where the robots in "running WallyOS" are (the same day that number shows)
  const shown = running(t, y, now.getUTCHours()) === t.total ? t : y;

  return {
    running: running(t, y, now.getUTCHours()),
    week: await period("week", weekOf(now.getTime())),
    month: await period("month", monthOf(now.getTime())),
    countries: Object.keys(shown.countries).filter((c) => c !== "??").length,
    today: { total: t.total, countries: t.countries, versions: t.versions },
    yesterday: { total: y.total, countries: y.countries, versions: y.versions },
    days: days.map((x) => ({ date: x.date, total: x.total })),
    countryInfo,
  };
}

async function data(env) {
  return json(await summary(env), 200, { "cache-control": "public, max-age=300" });
}

// A picture of the count for the README (GitHub shows images, not scripts). Links to the full page.
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

async function card(env) {
  const s = await summary(env);
  const W = 1000, H = 500;
  const bg = "#14110b", panel = "#1f1a10", line = "#3a301c", gold = "#f2b233", text = "#f3ead7", muted = "#b8a888", empty = "#2a2416";
  const font = 'font-family="-apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif"';
  const o = [];
  const box = (x, y, w, h) => o.push(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="10" fill="${panel}" stroke="${line}"/>`);
  const t = (x, y, size, fill, str, extra = "") => o.push(`<text x="${x}" y="${y}" ${font} font-size="${size}" fill="${fill}" ${extra}>${esc(str)}</text>`);

  const nCountries = s.countries;

  o.push(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="WallyOS robots: ${s.running} running WallyOS, ${s.yesterday.total} yesterday, ${nCountries} countries">`);
  o.push(`<rect x="0.5" y="0.5" width="${W - 1}" height="${H - 1}" rx="14" fill="${bg}" stroke="${line}"/>`);
  t(24, 46, 24, gold, "How many robots run WallyOS?", 'font-weight="700"');
  t(W - 24, 46, 13, muted, "live · counted once a day per robot · UTC", 'text-anchor="end"');

  // tiles
  const tw = (W - 48 - 32) / 3;
  [[s.running, "robots running WallyOS"], [s.yesterday.total, "robots yesterday"], [nCountries, "countries"]].forEach(([n, l], i) => {
    const x = 24 + i * (tw + 16);
    box(x, 70, tw, 84);
    t(x + 18, 120, 36, text, n, 'font-weight="700"');
    t(x + 18, 142, 13, muted, l);
  });

  // map
  box(24, 170, 600, 306);
  t(42, 196, 15, gold, "Where they are", 'font-weight="700"');
  const max = Math.max(1, ...Object.values(counts));
  const shade = (n) => {
    const k = max === 1 ? 1 : (n - 1) / (max - 1), a = [0x96, 0x69, 0x1d], b = [0xf2, 0xb2, 0x33];
    return "#" + a.map((v, i) => Math.round(v + (b[i] - v) * k).toString(16).padStart(2, "0")).join("");
  };
  o.push(`<g transform="translate(44,206) scale(${(560 / MAP_W).toFixed(3)})">`);
  for (const [c, d] of MAP) o.push(`<path d="${d}" fill="${counts[c] ? shade(counts[c]) : empty}" stroke="${bg}" stroke-width="0.5"/>`);
  o.push("</g>");

  // robots per day, last 30 days
  const rx = 640, rw = W - 24 - rx;
  box(rx, 170, rw, 150);
  t(rx + 18, 196, 15, gold, "Robots per day", 'font-weight="700"');
  const end = today();
  const byDate = new Map(s.days.map((d) => [d.date, d.total]));
  const series = [];
  for (let i = 29; i >= 0; i--) series.push(byDate.get(dayBefore(end, i)) || 0);
  const peak = Math.max(1, ...series);
  const cx = rx + 18, cw = rw - 36, cy = 212, ch = 80, bw = cw / 30;
  o.push(`<line x1="${cx}" y1="${cy + ch}" x2="${cx + cw}" y2="${cy + ch}" stroke="${line}"/>`);
  series.forEach((v, i) => {
    if (!v) return;
    const h = Math.max(3, (v / peak) * ch);
    o.push(`<rect x="${(cx + i * bw + 1.5).toFixed(1)}" y="${(cy + ch - h).toFixed(1)}" width="${(bw - 3).toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${gold}"/>`);
  });
  t(cx, cy + ch + 18, 11, muted, dayBefore(end, 29).slice(5));
  t(cx + cw, cy + ch + 18, 11, muted, "today", 'text-anchor="end"');
  t(rx + rw - 18, 196, 12, muted, "last 30 days", 'text-anchor="end"');

  // top countries
  box(rx, 336, rw, 140);
  t(rx + 18, 362, 15, gold, "Top countries", 'font-weight="700"');
  const top = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 4);
  if (!top.length) t(rx + 18, 392, 13, muted, "No robots yet");
  const tmax = top.length ? top[0][1] : 1, barX = rx + 160, barW = rw - 160 - 50;
  top.forEach(([c, n], i) => {
    const y = 390 + i * 24;
    const name = c === "??" ? "Unknown" : COUNTRY.of(c) || c;
    t(rx + 18, y, 13, text, name.length > 18 ? name.slice(0, 17) + "…" : name);
    o.push(`<rect x="${barX}" y="${y - 10}" width="${Math.max(4, (n / tmax) * barW).toFixed(1)}" height="11" rx="3" fill="${gold}"/>`);
    t(rx + rw - 18, y, 13, muted, n, 'text-anchor="end"');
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

// Discord posts (src/discord.js): new releases every five minutes (and the hourly start of the status picture
// workflow on GitHub), the summary on Mondays.
// These must be the same texts as the crons in wrangler.toml.
const STATUS_CRON = "*/5 * * * *";
const WEEKLY_CRON = "41 9 * * 1";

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
    if (url.pathname === "/v1/card.svg" && request.method === "GET") return card(env);
    return json({ ok: false }, 404);
  },

  // Every five minutes: Discord releases (hourly: the status picture). Monday morning: the Discord summary. Each night: the per-day robot codes
  // and address hashes are deleted after two days, and the daily totals after KEEP_DAYS.
  async scheduled(event, env) {
    if (event.cron === STATUS_CRON) return everyFiveMinutes(event, env);
    if (event.cron === WEEKLY_CRON) return weeklySummary(env);
    const keep = dayBefore(today(), 1);
    await env.DB.batch([
      env.DB.prepare("DELETE FROM seen WHERE day < ?").bind(keep),
      env.DB.prepare("DELETE FROM ips WHERE day < ?").bind(keep),
      env.DB.prepare("DELETE FROM counts WHERE day < ?").bind(dayBefore(today(), KEEP_DAYS)),
      // a finished week or month keeps only its total; its codes are deleted
      env.DB.prepare(
        "INSERT OR REPLACE INTO period_totals (kind, period, n) SELECT kind, period, COUNT(*) FROM period_seen " +
          "WHERE (kind = 'week' AND period <> ?) OR (kind = 'month' AND period <> ?) GROUP BY kind, period"
      ).bind(weekOf(), monthOf()),
      env.DB.prepare("DELETE FROM period_seen WHERE (kind = 'week' AND period <> ?) OR (kind = 'month' AND period <> ?)")
        .bind(weekOf(), monthOf()),
    ]);
  },
};
