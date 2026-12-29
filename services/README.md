# Services

The two small Cloudflare services behind WallyOS:

- `wallyos-count`: the robot count, its map and the card in the README
- `wallyos-dl`: downloads over plain http for robots

Each one is deployed from its own folder with `wrangler deploy`. Setup notes are at the top of each `wrangler.toml`.
The `IP_SALT` and `GITHUB_TOKEN` secrets are stored on Cloudflare only, never here.
