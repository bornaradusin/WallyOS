#!/bin/sh
# Copies the count page and the setup page (../../site) into public/ with the banner, then deploys.
set -e
cd "$(dirname "$0")"
rm -rf public
cp -r ../../site public
cp ../../docs/wallyos-banner-dark.png public/count/banner-v2.png
cp ../../docs/wallyos-banner-dark.png public/setup/banner-v2.png
npx wrangler deploy
