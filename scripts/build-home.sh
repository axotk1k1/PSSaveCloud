#!/usr/bin/env bash
# Builds ps5/pscloud-dashboard.elf for the home server.
# Needs: HOME_PASS (env, or `HOME_PASS=...` in ./home.env, which is git-ignored).
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f home.env ] && . ./home.env
: "${HOME_PASS:?Set HOME_PASS (WebDAV password) in the environment or in home.env}"
export PS5_PAYLOAD_SDK="${PS5_PAYLOAD_SDK:-/opt/ps5-payload-sdk}"

SQL=ps5/third_party/sqlite
if [ ! -f "$SQL/sqlite3.c" ]; then
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  curl --fail --location --retry 3 -s https://www.sqlite.org/2024/sqlite-amalgamation-3460100.zip -o "$tmp/sqlite.zip"
  echo "77823cb110929c2bcb0f5d48e4833b5c59a8a6e40cdea3936b99e199dbbe5784  $tmp/sqlite.zip" | sha256sum --check
  unzip -q "$tmp/sqlite.zip" -d "$tmp"
  mkdir -p ps5/third_party && mv "$tmp/sqlite-amalgamation-3460100" "$SQL"
fi

make -C ps5 dashboard HOME_PASS="$HOME_PASS" ${HOME_URL:+HOME_URL="$HOME_URL"} ${HOME_USER:+HOME_USER="$HOME_USER"}
ls -la ps5/pscloud-dashboard.elf
