// Discord posts, done here instead of a GitHub workflow (that one filled the public Actions tab every five minutes).
// Every five minutes: new WallyOS and wire-pod releases go to the downloads channels and #announcements.
// Monday morning: the development summary of last week. Once an hour the GitHub workflow "Discord status picture"
// is started for the project-status picture (drawing it needs more CPU than Cloudflare's free plan gives).
// Only public data is read. No user text or identity is copied into Discord. Only fetch and JSON work here, so each
// run stays within the free plan's CPU time (waiting for GitHub or Discord doesn't count).
//
// Secrets (Discord webhook addresses): DISCORD_WALLYOS, DISCORD_WIREPOD, DISCORD_ANNOUNCEMENTS, DISCORD_STATUS.
// GITHUB_TOKEN: the fine-grained token for the WallyOS repository (Actions read and write) that starts the status
// workflow; it is also used to read public GitHub data (a higher rate limit than reading anonymously).
// Which releases were posted is kept in the D1 table discord_posts (see schema.sql), so none is posted twice.

const OWNER = "bornaradusin";
const PROJECTS = ["WallyOS", "wire-pod"];
const COLOR = 16757540;
const STATUS_CHANNEL = "1587077649761697991";
const ROLES = { WallyOS: "1587076949686222981", "wire-pod": "1587077010696437810" };      // pinged for 24 hours
const DOWNLOADS_CHANNEL = { WallyOS: "1587069264320266280", "wire-pod": "1587069280154026066" };

// ---------- small helpers ----------

const iso = (t) => t.toISOString().slice(0, 19) + "Z";                 // 2026-12-28T00:00:00Z
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const two = (n) => String(n).padStart(2, "0");

async function github(env, path) {
  const headers = { "user-agent": "WallyOS-community/1.0", accept: "application/vnd.github+json" };
  if (env.GITHUB_TOKEN) headers.authorization = "Bearer " + env.GITHUB_TOKEN;
  const r = await fetch("https://api.github.com/" + path, { headers, signal: AbortSignal.timeout(15000) });
  if (!r.ok) throw new Error("GitHub answered " + r.status + " for " + path.split("?")[0]);
  return r.json();
}

async function search(env, project, query) {
  const q = new URLSearchParams({ q: `repo:${OWNER}/${project} is:issue ${query}`, per_page: "5", sort: "updated", order: "desc" });
  const data = await github(env, "search/issues?" + q);
  if (data.incomplete_results) throw new Error("Incomplete GitHub search, keeping last snapshot");
  return [Number(data.total_count), data.items.map((i) => Number(i.number))];
}

const validHook = (hook) => /^https:\/\/discord\.com\/api\/webhooks\/\d+\/[\w-]+$/.test(hook || "");

// ---------- release posts (downloads channel and #announcements) ----------

// Python's str.partition("\n"): the first line and the rest
const partition = (s) => {
  const i = s.indexOf("\n");
  return i < 0 ? [s, ""] : [s.slice(0, i), s.slice(i + 1)];
};

function releaseBody(project, release, feed) {
  const base = `https://github.com/${OWNER}/${project}/releases/`;
  if (!release.html_url.startsWith(base + "tag/")) throw new Error("Unexpected release address");
  const links = release.assets.map((asset) => {
    if (!asset.browser_download_url.startsWith(base + "download/")) throw new Error("Unexpected download address");
    return `[${asset.name}](${asset.browser_download_url})`;
  });
  const body = {
    username: project + " releases",
    allowed_mentions: { parse: [] },
    embeds: [{
      title: project + " " + release.tag_name,
      url: release.html_url,
      color: COLOR,
      description: "**Downloads**\n" + links.join("\n") + "\n\n[Release notes on GitHub](" + release.html_url + ")",
    }],
  };
  if (feed !== "announcements") return body;

  // #announcements: what's new, from the release notes, and the role ping while the release is less than a day old
  if (Date.now() - Date.parse(release.published_at) < 24 * 3600 * 1000) {
    const role = ROLES[project];
    body.content = `<@&${role}>`;
    body.allowed_mentions = { parse: [], roles: [role] };
  }
  let notes = (release.body || "").replace(/\r/g, "");
  notes = notes.replace(/^To install or update, see .*$/gim, "");
  const sections = notes.split(/^#{1,4} +/m);
  const keep = sections.slice(1).filter((s) => !/^(install|reporting|what to test|downloads|checksums)/i.test(s));
  notes = keep.map((s) => {
    const [head, rest] = partition(s);
    return "**" + head.trim() + "**\n" + rest.trim();
  }).join("\n\n").trim() || sections[0].trim();
  const chars = Array.from(notes);                                       // count letters as Python does, not UTF-16 units
  if (chars.length > 3300) {
    const cut = chars.slice(0, 3300).join("");
    const nl = cut.lastIndexOf("\n");
    notes = (nl < 0 ? cut : cut.slice(0, nl)).trimEnd() + "…";
  }
  const embed = body.embeds[0];
  embed.title = `${project} ${release.tag_name} — What’s new`;
  embed.description = (notes || "See the full release notes below.") +
    `\n\n[Full release notes](${release.html_url}) · Downloads in <#${DOWNLOADS_CHANNEL[project]}>`;
  return body;
}

// Posts the latest stable, fully uploaded release once to each feed. The receipt (Discord's message id) is saved
// only after Discord confirms the post; if that can't be confirmed nothing is saved and the next run tries again.
async function postRelease(env, project, release, feed) {
  if (release.draft || release.prerelease || !release.assets.length || !release.assets.every((a) => a.state === "uploaded"))
    return;                                                              // not ready yet: the next run looks again
  const key = (feed === "downloads" ? "discord-v1" : "announce-v1") + "-" + project + "-" + release.id;
  if (await env.DB.prepare("SELECT 1 FROM discord_posts WHERE key = ?").bind(key).first()) return;

  const hook = feed === "announcements" ? env.DISCORD_ANNOUNCEMENTS : project === "WallyOS" ? env.DISCORD_WALLYOS : env.DISCORD_WIREPOD;
  if (!String(hook || "").startsWith("https://discord.com/api/webhooks/")) throw new Error("Missing or invalid Discord webhook");
  const body = releaseBody(project, release, feed);
  let message;
  try {
    const r = await fetch(hook + "?wait=true", {
      method: "POST",
      headers: { "content-type": "application/json", "user-agent": "WallyOS-Downloads/1.0" },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(30000),
    });
    if (!r.ok) throw new Error("Discord returned HTTP " + r.status);
    message = await r.json();
  } catch (e) {
    throw new Error(String(e.message).startsWith("Discord returned") ? e.message : "Could not confirm delivery. Check Discord before retrying.");
  }
  await env.DB.prepare("INSERT OR IGNORE INTO discord_posts (key, message_id, posted) VALUES (?, ?, ?)")
    .bind(key, String(message.id), iso(new Date())).run();
  console.log("Posted " + key);
}

// ---------- Monday: development summary of last week ----------

export async function weeklySummary(env) {
  const now = new Date();
  const day0 = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
  const end = new Date(day0 - ((now.getUTCDay() + 6) % 7) * 86400000);  // this Monday 00:00 UTC
  const start = new Date(end - 7 * 86400000);
  const lastDay = new Date(end - 86400000);
  const date = (t) => t.toISOString().slice(0, 10);
  const parts = [];
  for (const project of PROJECTS) {
    const url = `https://github.com/${OWNER}/${project}`;
    const window = date(start) + ".." + date(lastDay);
    const [opened] = await search(env, project, "created:" + window);
    const [closed, numbers] = await search(env, project, "closed:" + window);
    const api = `repos/${OWNER}/${project}`;
    const releases = (await github(env, api + "/releases?per_page=100"))
      .filter((x) => !x.draft && !x.prerelease && iso(start) <= x.published_at && x.published_at < iso(end) && /^v?[\d.]+$/.test(x.tag_name))
      .map((x) => x.tag_name);
    const changes = await github(env, api + "/commits?" + new URLSearchParams({ since: iso(start), until: iso(new Date(end - 1000)), per_page: "100" }));
    if (changes.length || opened || closed || releases.length) {
      const lines = [`**${project}**`];
      if (releases.length) lines.push("Released " + releases.slice(0, 8).map((v) => `[${v}](${url}/releases/tag/${v})`).join(" · "));
      if (changes.length)
        lines.push(`[${changes.length}${changes.length === 100 ? "+" : ""} commits](${url}/commits/main/?since=${iso(start)}&until=${iso(end)})`);
      lines.push(`Issues opened ${opened} • Closed ${closed}`);
      if (numbers.length) lines.push("Closed " + numbers.map((n) => `[#${n}](${url}/issues/${n})`).join(" · "));
      parts.push(lines.join("\n"));
    }
  }
  if (!parts.length) return;
  const dm = (t) => `${two(t.getUTCDate())} ${MONTHS[t.getUTCMonth()]}`;
  const title = `Development summary • ${dm(start)} – ${dm(lastDay)} ${lastDay.getUTCFullYear()}`;

  const hook = env.DISCORD_STATUS;
  if (!validHook(hook)) throw new Error("Invalid webhook configuration");
  const payload = { allowed_mentions: { parse: [] }, embeds: [{ title, description: parts.join("\n\n"), timestamp: iso(now), color: COLOR }] };
  try {
    const r = await fetch(hook + "?wait=true", {
      method: "POST",
      headers: { "content-type": "application/json", "user-agent": "WallyOS-community/1.0" },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(20000),
    });
    if (!r.ok) throw new Error();
    if ((await r.json()).channel_id !== STATUS_CHANNEL) throw new Error();
  } catch {
    throw new Error("Discord delivery failed. Check project-status before retrying.");
  }
}

// ---------- every five minutes ----------

// New releases to Discord; at minute 15 of each hour also the GitHub workflow that draws the status picture.
export async function everyFiveMinutes(event, env) {
  const errors = [];
  for (const project of PROJECTS) {
    let release;
    try {
      release = await github(env, `repos/${OWNER}/${project}/releases/latest`);
    } catch (e) {
      errors.push(project + ": " + e.message);
      continue;
    }
    for (const feed of ["downloads", "announcements"]) {
      try {
        await postRelease(env, project, release, feed);
      } catch (e) {
        errors.push(`${project} ${feed}: ${e.message}`);
      }
    }
  }
  if (new Date(event.scheduledTime).getUTCMinutes() === 15) {
    try {
      await startStatusPicture(env);
    } catch (e) {
      errors.push("status picture: " + e.message);
    }
  }
  if (errors.length) throw new Error(errors.join("; "));
}

// GitHub's own timers often run hours late, so the status picture workflow is started from here.
async function startStatusPicture(env) {
  if (!env.GITHUB_TOKEN) throw new Error("GITHUB_TOKEN is not set: nothing started");
  const r = await fetch(
    `https://api.github.com/repos/${OWNER}/WallyOS/actions/workflows/discord-downloads.yml/dispatches`,
    {
      method: "POST",
      headers: {
        authorization: "Bearer " + env.GITHUB_TOKEN,
        accept: "application/vnd.github+json",
        "user-agent": "wallyos-count",
      },
      body: JSON.stringify({ ref: "main" }),
      signal: AbortSignal.timeout(20000),
    }
  );
  if (!r.ok) throw new Error("GitHub answered " + r.status);
}
