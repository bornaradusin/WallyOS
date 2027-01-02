// Discord posts, done here instead of a GitHub workflow (that one filled the public Actions tab every five minutes).
// Every five minutes: new WallyOS and wire-pod releases go to the downloads channels and #announcements.
// Only public data is read. No user text or identity is copied into Discord. Only fetch and JSON work here, so each
// run stays within the free plan's CPU time (waiting for GitHub or Discord doesn't count).
//
// Secrets (Discord webhook addresses): DISCORD_WALLYOS, DISCORD_WIREPOD, DISCORD_ANNOUNCEMENTS.
// GITHUB_TOKEN: a fine-grained token, used only to read public GitHub data (a higher rate limit than reading anonymously).
// Which releases were posted is kept in the D1 table discord_posts (see schema.sql), so none is posted twice.

const OWNER = "bornaradusin";
const PROJECTS = ["WallyOS", "wire-pod"];
const COLOR = 16757540;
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

// ---------- every five minutes ----------

// New releases to Discord.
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
  if (errors.length) throw new Error(errors.join("; "));
}
