#!/usr/bin/env bash
# Builds ps5/pscloud-dashboard.elf.
#   scripts/build-home.sh            with your cloud built in. Needs HOME_PASS (env, or
#                                    `HOME_PASS=...` in ./home.env, which is git-ignored).
#   scripts/build-home.sh --public   without any password: the user sets the cloud up in
#                                    the dashboard. This one may be shared.
set -euo pipefail
cd "$(dirname "$0")/.."
public=''
case "${1:-}" in
  --public) public=1 ;;
  '') [ -f home.env ] && . ./home.env
      : "${HOME_PASS:?Set HOME_PASS (WebDAV password) in the environment or in home.env, or use --public}" ;;
  *) echo "Usage: $0 [--public]" >&2; exit 2 ;;
esac
export PS5_PAYLOAD_SDK="${PS5_PAYLOAD_SDK:-/opt/ps5-payload-sdk}"

SQL=ps5/third_party/sqlite
if [ ! -f "$SQL/sqlite3.c" ]; then
  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  curl --fail --location --retry 3 -s https://www.sqlite.org/2024/sqlite-amalgamation-3460100.zip -o "$tmp/sqlite.zip"
  echo "77823cb110929c2bcb0f5d48e4833b5c59a8a6e40cdea3936b99e199dbbe5784  $tmp/sqlite.zip" | sha256sum --check
  unzip -q "$tmp/sqlite.zip" -d "$tmp"
  mkdir -p ps5/third_party && mv "$tmp/sqlite-amalgamation-3460100" "$SQL"
fi

if [ -n "$public" ]; then
  make -C ps5 dashboard HOME_PASS= HOME_CA=
else
  make -C ps5 dashboard HOME_PASS="$HOME_PASS" ${HOME_URL:+HOME_URL="$HOME_URL"} ${HOME_USER:+HOME_USER="$HOME_USER"}
fi
ls -la ps5/pscloud-dashboard.elf
