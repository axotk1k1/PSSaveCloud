#!/bin/sh
# PSSaveCloud: keep your PS5 saves on this computer (Linux or macOS).
# Shares one folder over WebDAV on your home network with rclone. Stop it with Ctrl+C.
# Run it:  sh start-linux-mac.sh
PS5_PASSWORD=''
PORT="${PS5_PORT:-8091}"
set -u
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

if ! command -v rclone >/dev/null 2>&1; then
  echo "rclone is not installed. Install it, then run this script again:"
  echo "  Linux:  sudo apt install rclone     (or your system's package manager)"
  echo "  macOS:  brew install rclone"
  echo "  Or download it from https://rclone.org/downloads/"
  exit 1
fi

printf 'Folder for your saves (press Enter for %s/PS5_Saves): ' "$here"
read -r folder || folder=''
[ -n "$folder" ] || folder="$here/PS5_Saves"
case $folder in "~/"*) folder="$HOME/${folder#??}" ;; esac

password=$PS5_PASSWORD
if [ -z "$password" ]; then
  printf 'Password for the PS5 (press Enter to make one up): '
  read -r password || password=''
fi
if [ -z "$password" ]; then
  password=$(LC_ALL=C tr -dc 'abcdefghjkmnpqrstuvwxyz23456789' </dev/urandom | head -c 8)
fi
if [ "${#password}" -lt 6 ]; then echo "Use a password of at least 6 characters."; exit 1; fi

mkdir -p "$folder/PS5Backups" || exit 1

# This computer's addresses on the home network, the one used for the internet first.
list_addresses() {
  if command -v ip >/dev/null 2>&1; then
    ip -4 route get 192.0.2.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p'
    ip -4 -o addr show scope global 2>/dev/null | awk '{print $4}' | cut -d/ -f1
  else
    interface=$(route -n get default 2>/dev/null | awk '/interface:/{print $2}')
    [ -n "$interface" ] && ipconfig getifaddr "$interface" 2>/dev/null
    ifconfig 2>/dev/null | awk '$1=="inet"{print $2}'
  fi
}
addresses=$(list_addresses | grep -E '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)' | awk '!seen[$0]++')
first=$(printf '%s\n' "$addresses" | head -n 1)
[ -n "$first" ] || first='<IP-address-of-this-computer>'

echo
echo "============================================================"
echo "  On your PS5 page: Cloud settings -> My PC. Enter:"
echo
echo "    URL:      http://$first:$PORT/PS5Backups"
echo "    Login:    ps5"
echo "    Password: $password"
echo
others=$(printf '%s\n' "$addresses" | sed 1d | tr '\n' ' ')
[ -n "$others" ] && echo "  Not working? This computer also has: $others"
echo "  Saves are kept in: $folder"
echo "  Keep this window open. Press Ctrl+C to stop."
echo "  If the PS5 cannot connect, allow port $PORT in the firewall."
echo "============================================================"
echo
exec rclone serve webdav "$folder" --addr ":$PORT" --user ps5 --pass "$password"
