CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, country TEXT NOT NULL, version TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, country, version));
CREATE TABLE IF NOT EXISTS seen (day TEXT NOT NULL, id TEXT NOT NULL, country TEXT, version TEXT, PRIMARY KEY (day, id));
-- week and month codes (WallyOS 1.4.7+), deleted when the week or month is over; only the totals stay
CREATE TABLE IF NOT EXISTS period_seen (kind TEXT NOT NULL, period TEXT NOT NULL, id TEXT NOT NULL, PRIMARY KEY (kind, period, id));
CREATE TABLE IF NOT EXISTS period_totals (kind TEXT NOT NULL, period TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (kind, period));
CREATE TABLE IF NOT EXISTS ips (day TEXT NOT NULL, ip TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, ip));
-- Releases already posted to Discord (key as discord-v1-<project>-<release id> or announce-v1-...), so none is posted twice.
CREATE TABLE IF NOT EXISTS discord_posts (key TEXT PRIMARY KEY, message_id TEXT NOT NULL, posted TEXT NOT NULL);
-- Posted earlier by the GitHub workflow (its delivery receipts, 2026-12-29); their Discord message ids weren't kept there.
INSERT OR IGNORE INTO discord_posts (key, message_id, posted) VALUES
  ('discord-v1-WallyOS-500666875', '?', 'github'), ('announce-v1-WallyOS-500666875', '?', 'github'),
  ('discord-v1-WallyOS-501326576', '?', 'github'), ('announce-v1-WallyOS-501326576', '?', 'github'),
  ('discord-v1-WallyOS-502152416', '?', 'github'), ('announce-v1-WallyOS-502152416', '?', 'github'),
  ('discord-v1-WallyOS-502890343', '?', 'github'), ('announce-v1-WallyOS-502890343', '?', 'github'),
  ('discord-v1-wire-pod-500674578', '?', 'github'), ('announce-v1-wire-pod-500674578', '?', 'github'),
  ('discord-v1-wire-pod-501329222', '?', 'github'), ('announce-v1-wire-pod-501329222', '?', 'github'),
  ('discord-v1-wire-pod-502166271', '?', 'github'), ('announce-v1-wire-pod-502166271', '?', 'github'),
  ('discord-v1-wire-pod-502957098', '?', 'github'), ('announce-v1-wire-pod-502957098', '?', 'github');
