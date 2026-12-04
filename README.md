<p align="center">
  <img src="PSSaveCloud.png" alt="PSSaveCloud" width="220"/>
</p>

<h1 align="center">PSSaveCloud</h1>

<p align="center">
  <a href="https://t.me/hdrezkaps5"><img src="https://img.shields.io/badge/Telegram-Support%20%26%20Community-26a5e4?logo=telegram&logoColor=white" alt="Telegram support group"/></a><br/>
  <b>💬 Support &amp; Community (Telegram): <a href="https://t.me/hdrezkaps5">https://t.me/hdrezkaps5</a></b><br/>
  <b>💬 Поддержка и обсуждение (Telegram): <a href="https://t.me/hdrezkaps5">https://t.me/hdrezkaps5</a></b>
</p>

<p align="center">
  <b>Back up, share and sync your PS5 game saves from any browser — with your own private WebDAV cloud.</b><br/>
  <sub>Резервное копирование, перенос и синхронизация сохранений PS5 через браузер — со своим приватным WebDAV-облаком.</sub>
</p>

<p align="center">
  <a href="#english">English</a> · <a href="#русский">Русский</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-1.4.0-8b7bff?logo=github&logoColor=white" alt="Version 1.4.0"/>
  <img src="https://img.shields.io/badge/PS5-jailbroken%201.00--13.60-4fc3ff?logo=playstation&logoColor=white" alt="For jailbroken PS5"/>
  <img src="https://img.shields.io/badge/WebDAV-AES--256-34d399" alt="WebDAV + AES-256"/>
</p>

---

<a id="english"></a>

## 🇬🇧 English

**PSSaveCloud** runs as a single ELF payload on an already-jailbroken PS5 and serves its whole
interface over your home network. Forked from
[bc160201983/ps5-cloud-save](https://github.com/bc160201983/ps5-cloud-save) (base `0.34.28`) and
adapted for your own WebDAV storage (your computer, a NAS, Nextcloud, Yandex Disk or Koofr). It has no Google sign-in of its own; Google Drive is reachable through Koofr.
The console never updates itself; the dashboard in your browser only checks GitHub for a newer release.

There is nothing to install on your PC or phone. Build or send `pscloud-dashboard.elf` to the
console, open `http://<PS5-IP>:8082` in a browser on the same network, and manage your saves from
a desktop, tablet or phone.

PSSaveCloud brings together everything you need to keep your progress safe:

- Back up every game's saves, automatically when you close a game or every night;
- Keep versions on your computer, your own WebDAV server (rclone, Nextcloud, NAS) or Yandex Disk, optionally encrypted (AES-256);
- **Sync between two PS5s**, over your home network or through your WebDAV cloud;
- Move saves between profiles of one PS5 and between regions of a game;
- Share a save with another PS5 across firmware versions or game regions;
- Copy saves to an exFAT USB drive and restore them back;
- Inspect `/data/pscloud` storage usage and free up space safely.

> **One payload. Your saves, on every PS5 you own.**

<p align="center">
  <img src="docs/screenshots/home.png" width="49%" alt="Home: your games, now playing and backup status"/>
  <img src="docs/screenshots/game.png" width="49%" alt="A game: sync status, back up, share, cloud versions and USB"/>
</p>
<p align="center">
  <img src="docs/screenshots/settings.png" width="49%" alt="Sync with your other PS5 on the network"/>
  <img src="docs/screenshots/storage.png" width="49%" alt="Storage: what PSSaveCloud keeps and free up space"/>
</p>

<p align="center"><sub>Screenshots use made-up demo games.</sub></p>

---

### 💾 Keep your saves on your PC or Yandex Disk in 2 minutes

This is for a **public build** (built without a password). A build with a built-in server only shows that server.

```mermaid
flowchart LR
    PS5["🎮 PS5<br/>PSSaveCloud"] -- "http:// on your home Wi-Fi/LAN" --> PC["💻 Your PC<br/>pc-server script → folder PS5_Saves"]
    PS5 -- "https:// over the internet" --> YA["☁️ Yandex Disk<br/>folder PS5Backups"]
    PHONE["📱 Browser<br/>http://PS5-IP:8082"] -. "set up once" .-> PS5
```

**💻 My computer**

1. Open `http://<PS5-IP>:8082` on the computer, go to **Cloud settings → My computer** and press **Download the script for Windows** (or **Linux or macOS**). The password on the page is already inside it. The same scripts are in [`pc-server/`](pc-server/).
2. Run it: double-click the `.bat` on Windows, or `sh pssavecloud-start-linux-mac.sh`. Press Enter to keep the offered folder. It needs [rclone](https://rclone.org/downloads/); on Windows the script offers to download the official portable one. If the firewall asks, allow **private networks**.
3. Replace the example IP address on the page with the one the script window shows, then press **Save and check**.

Keep the script window open while the PS5 uploads. Plain HTTP is not encrypted: use it only on a home network you trust. Give your computer a fixed IP address in the router so it does not change.

**☁️ Yandex Disk**

1. Create an **app password** for WebDAV (files) at [id.yandex.ru/security/app-passwords](https://id.yandex.ru/security/app-passwords). Your mail password will not work.
2. **Cloud settings → Yandex Disk**: enter your login and the app password, press **Save and check**.

**🇪🇺 Koofr (also a bridge to Google Drive, OneDrive, Dropbox)** *(not tested with a real account)*

1. For Google Drive, OneDrive or Dropbox, connect it in your Koofr account first.
2. Create an app password: [app.koofr.net](https://app.koofr.net) → Preferences → Password → App passwords.
3. **Cloud settings → Koofr**: choose the storage, enter your Koofr e-mail and the app password, press **Save and check**. If you renamed the storage in Koofr, change the address under **Advanced**.

**⚙️ Other WebDAV (Nextcloud, NAS)**: enter the folder address (`https://…`, or `http://…` on your home network), login and password.

---

### ✨ Features

- **New-release notice.** The version is shown beside the logo. Your browser checks [GitHub releases](https://github.com/axotk1k1/PSSaveCloud/releases) every few hours and shows a banner when a newer one is published; **Check for updates** is in Cloud settings. Nothing is downloaded or installed.
- **English and Russian dashboard.** Game cards with covers, slot counts and the time of the last save; filters for all, installed and cloud-only games (not installed, with a backup kept on the PS5); quick actions behind **•••**. Switch the language with the flag button; the choice is remembered in the browser.
- **Home-screen tile, quiet start** *(beta)*. PSSaveCloud registers a **PSSaveCloud** tile (`PSSC00001`) under **Media** that opens the dashboard whenever you press it. At start it stays in the background: only a notification, no window on the screen, so autoloading it does not interrupt you. To have the PS5 browser open the dashboard at start (never over a running game), turn on **Cloud settings → Open PS5 window on startup**. An empty file `/data/pscloud/no-browser`, used by earlier versions, keeps the window closed until the switch is turned on. The payload must be running for the page to load. Copies of the system application databases are kept in `/data/pscloud/` from before the registration.
- **Your cloud, two ways.** Build with `HOME_PASS` and the server, login, password and optional `home-ca.pem` are compiled in. Build without it (`--public`) and set up your computer, Yandex Disk, Koofr or any WebDAV on the Cloud settings page. Plain `http://` is accepted only on your home network. There is no Google Drive and no self-update.
- **Back up when you close a game.** PSSaveCloud notices when a game has really closed (not just between autosaves) and backs it up, with a notification on the PS5. This also covers a game that was already open when PSSaveCloud started. Each game has its own switch, saved on the console; the home page and a notification say when it is off.
- **Back up all games** in one go, or **every night** at the hour you choose. Unchanged saves are skipped.
- **Readable save names.** Slots show the PS5's own labels, like `"Slot 1 [Auto] A Debt Repaid"`, with each slot's picture.
- **Sync between your PS5s.** Link your profile on each console, then every game shows *In sync*, *This PS5 is newer*, *Your other PS5 is newer*, *Both changed*, *Only on this PS5* or *Other PS5 not reachable*.
  - **Over your home network**, no cloud needed: *Find on my network*, then sync.
  - **Get the newer save** or **Send to my other PS5** with one button.
  - **Sync this game**, per game: backs it up on close and brings newer progress over automatically.
- **Share saves with anyone.** Export a game's progress as a ZIP and receive one from another PS5. Only the progress is shared, and the receiving console keeps its own save keys.
- **Write saves this PS5 does not have yet** *(experimental)*. Missing slots are created the way the console creates saves, even when the game is not installed or was never played on this profile. Firmware 12.40 and 13.60 cannot create full-sized containers this way; there the game has to create the slots first.
- **Move saves to another profile** *(beta, not yet tried on a console)*. On the **Move to another game** tab choose the **Target profile**, then the game and the slots. A save the target profile already has keeps its own details and keys and receives only the game files, so it stays that profile's. A new save is bound to the target profile and the account the PS5 records for it. The target profile must have started the game once; on firmware 12.40 and 13.60 a new save is made as a copy of one of its saves. The previous saves are kept for rollback. A game that stores the account inside its own save data may still refuse a moved save.
- **GarlicMgr archives from your PC** *(beta, not yet tried on a console)*. **Upload a backup from your PC** on the Back up tab also takes `PPSAxxxxx_saves_dec.zip` and `PPSAxxxxx_saves.zip` of [GarlicMgr](https://github.com/earthonion/garlic-savemgr) and tells the formats apart by itself. Pick whose saves (by account), the receiving profile and, for each save, the slot it replaces or a new one; saves of another region of the game are moved too. Checked on a temporary copy, then written with a rollback copy; existing slots keep their own keys and owner, new ones are bound to the receiving profile. An encrypted `_saves.zip` opens only on the PS5 that made it; from another PS5 use the decrypted export.
- **Move saves to another region** *(home build, beta)*. Put a save of the same game under another title ID, choosing slots from a visual picker: each replaces an existing save or becomes a new one after checking the game key. On 12.40 and 13.60 a new save is created by copying an existing slot *(not yet confirmed in-game on a console)*.
- **Change values in a save & running game** *(beta)*. Find numbers in saves or running game memory, narrow them down, save named edit profiles, queue changes with checksum repair and rollback copies, or freeze values in live memory (Freeze is disabled on console since `0.34.11` after crashes on 11.40; live memory editing and portable edit profiles await PS5 in-game verification).
- **Encryption.** Optionally lock everything you upload with your own password (AES-256-GCM) before it leaves the console.
- **USB drives.** Save a game to an exFAT USB drive, copy all backups, and restore from it. Duplicate copies are skipped.
- **Stop from the browser** *(home build)*. **Stop process** cleanly stops PSSaveCloud on the PS5 and frees port `8082` without rebooting; refused while saves are being written or uploaded.
- **Storage visibility & safe restore.** Everything PSSaveCloud keeps lives in `/data/pscloud`. Restores and replaces only run on a closed game, after verifying a temporary copy, and always preserve a rollback backup.

---

### 🚀 Getting started & Building

#### Prerequisites
- Jailbroken PS5 (firmware 1.00–13.60 supported by [PS5 Payload SDK](https://github.com/ps5-payload-dev/sdk)) with an ELF loader on port `9021`
- Linux build environment with `clang-18`, `lld-18`, `python3`, `curl`, `unzip`, and the PS5 Payload SDK (with curl/OpenSSL libraries) at `/opt/ps5-payload-sdk` (`PS5_PAYLOAD_SDK`)
- Somewhere to keep saves: your computer (see above), Yandex Disk, or a WebDAV server (`rclone serve webdav`, Nextcloud, Synology/QNAP NAS)

#### Download the ready build

Get `pscloud-dashboard.elf` from the [latest release](https://github.com/axotk1k1/PSSaveCloud/releases/latest), check it against `SHA256SUMS.txt`, and continue at step 4 below. It carries no password: set your cloud up on the Cloud settings page. Building it yourself is only needed to change it or to build your server in.

#### Build `pscloud-dashboard.elf`

**Public build (no password inside, set the cloud up in the browser):** run `scripts/build-home.sh --public`, then continue at step 4. This ELF may be shared.

**Build with your server inside:**
1. Create `home.env` (git-ignored) or export environment variables:
   ```bash
   export HOME_URL="https://your-server.local:8091/PS5Backups"
   export HOME_USER="ps5"
   export HOME_PASS="your-strong-webdav-password"
   ```
2. *(Optional)* If your WebDAV server uses a self-signed certificate, place the CA/server PEM certificate at `ps5/home-ca.pem` (or pass `HOME_CA=/path/to/cert.pem`) so it is appended to the embedded TLS trust bundle.
3. Build the dashboard payload:
   ```bash
   scripts/build-home.sh
   # or manually:
   make -C ps5 dashboard HOME_URL="$HOME_URL" HOME_USER="$HOME_USER" HOME_PASS="$HOME_PASS"
   ```
   > ⚠️ **Security note:** `HOME_PASS` is compiled into `ps5/pscloud-dashboard.elf` in cleartext. Keep the built `.elf` file private (`chmod 600`) and never commit it.
4. Send `ps5/pscloud-dashboard.elf` to your PS5 ELF loader (port `9021`):
   ```bash
   python3 tools/send_payload.py <PS5-IP> ps5/pscloud-dashboard.elf
   ```
5. Open `http://<PS5-IP>:8082` in any browser on your local network.
6. *(Optional)* Add `pscloud-dashboard.elf` to your console autoloader (e.g. ProsperoMgr → Payloads → Settings → Autoloader) to start automatically on boot.

#### Host tests & UI preview
- Host tests (Linux, `libcurl`, `libcrypto`, `libsqlite3`):
  ```bash
  make test
  python3 -m unittest tests.test_shutdown
  ```
  *(Note: some upstream `tests/` cases target the multi-provider / Google Drive / GitHub updater UI removed in this home fork.)*
- Local browser UI preview with demo games:
  ```bash
  python3 tools/preview_dashboard.py 8086 --demo
  ```

---

### 🔁 Syncing two PS5s

1. On each console, open **Settings → Other PS5s on your network**, click **Find on my network** (or enter the other PS5's IP), and add it.
2. Under **Link with your other PS5**, match the profile on each console.
3. Open a game to see which console has newer progress, then use **Get the newer save**, **Send to my other PS5**, or enable **Sync this game**.

---

### 🧪 Status

| Area | Verification |
|---|---|
| **Tested on consoles (7.00 and 11.40)** | Backups and uploads; game-close backup; sharing between 7.00 and 11.40 (*Marvel's Wolverine* loaded in-game); readable save names; storage view; finding the other PS5 on the network |
| **Tested on consoles, in parts** | Creating a save container and adding a slot to the PS5's save list (test payloads on 7.00 and 11.40); game keystones are identical across consoles |
| **Tested only by automated tests** | Full sync/send between two consoles; per-slot save-time comparison; creating missing slots and writing saves of games not installed or never played (system menu and in-game loading not yet checked); changing values in a save (Edit tab); size-only upload check; encryption against a real cloud; USB drives; nightly backup; rest-mode behavior |
| **Home build on a 12.40 console** | Dashboard starts; game-close backup; manual backup and upload of one game to a home WebDAV server; moving a save from `PPSA08332` into an existing save of `PPSA08329` loaded in *God of War Ragnarök* (`0.34.34`); moving several saves into slots created by the game loaded with the right progress |
| **Known issues / Does not work** | Saves created by copying (`0.34.37`) did not appear in *God of War Ragnarök* on 12.40; file permissions cause was identified and fixed in `0.34.39` (not yet confirmed in-game). Creating fresh save containers on 12.40 and 13.60 makes a smaller container than requested (refused on `0.34.35`; since `0.34.37` cross-region move copies an existing slot instead, untested on console; sharing does not create slots on 12.40/13.60) |
| **Home build `0.34.40`, host tests only** | Backing up a slot without game files; moving saves to another region in other games; creating missing saves (including copy-based on 12.40); new save picker; stopping PSSaveCloud via **Stop process** |
| **`1.4.0` public release ELF** | Built from the public source without a password. **This ELF has not been run on a console** |
| **`1.4.0` GarlicMgr archives, tested on the PC only** | Format detection, profile split by account, decrypted and encrypted archives, import into another profile and another region with `account_id`/`user_id` rebinding, receiving `sce_sys` kept, keystone warning, rollback copy, message for an encrypted archive of another PS5, page flow in headless Chromium (English and Russian). **Not tried on a console or in a game**; opening an encrypted container was tested only with a simulation |
| **`1.4.0` every save slot listed, home build on a 12.40 console** | Starts as `1.4.0`; `/api/games` lists 278 slots, no longer cut at 256; *GTA VI* (`PPSA38500`) shows all 10 slots, including `SAVEDATASARC0000`–`0006`, with `sce_bu_*` hidden. Backup or move of those slots was not run there |
| **`1.3.0` public release ELF** | Built from the public source without a password. **This ELF has not been run on a console** |
| **`1.3.0` move to another profile, tested on the PC only** | Transfer into another profile and another region, new slot bound to the target, refusals, rollback copy, import into another profile, page flow in a desktop browser. **The transfer was not tried on a console or in a game** |
| **`1.3.0` home build on a 12.40 console** | Starts and reports `1.3.0` without opening the PS5 browser (by the log); `/api/users` reads the PS5 user registry: three profiles with three different accounts, one profile without an account. No check or transfer of saves was run there |
| **`1.2.2` public release ELF** | Built from the public source without a password. **This ELF has not been run on a console** |
| **`1.2.2` home build on a 12.40 console** | Starts and reports `1.2.2`; the log shows the tile already registered and **no PS5 browser opened at start**; the dashboard answers on port `8082`; the new setting reads as off; saving **Allow my other PS5 to update saves** answers HTTP 200 and writes `remote.conf` (saved as off; turning it on was not tried). **Not yet seen on screen:** that no window appears, and the tile opening the dashboard |
| **`1.2.2` startup switch, tested on the PC only** | Off by default, kept across restarts, old `no-browser` file respected, English and Russian. Turning it on and the browser then opening at start was **not tried on a console** |
| **`1.2.1` public release ELF** | Built from the public source without a password. **This ELF has not been run on a console** |
| **`1.2.1` home build on a 12.40 console** | Starts and reports `1.2.1`; manual backup and automatic backup after closing *Grand Theft Auto VI* uploaded to the home WebDAV server, hashes checked there |
| **`1.2.1` fixes, tested on the PC only** | Switched-off game shown on the home page and reported after closing; turning the switch on while playing; backup of a game already open at start. **Not yet seen on a console** |
| **`1.2.0` public release ELF** | Built from the public source without a password; automated tests pass. **This ELF has not been run on a console** |
| **`1.2.0` home build on a 12.40 console, from a PC browser** | Starts and reports `1.2.0`; saved settings unchanged; built-in server shown; **Check connection** succeeds over HTTPS |
| **`1.2.0` Koofr preset, tested on the PC only** | Card, storage list, translation, keeping an address with `%20`. **Not tested:** a real Koofr account, Google Drive, OneDrive or Dropbox through it |
| **`1.1.0` built-in cloud on a 12.40 console, from a PC browser** | Starts and reports `1.1.0`, `builtin_cloud: true`; saved settings unchanged; Cloud settings shows the built-in server; **Check connection** succeeds over HTTPS (HTTP 207) |
| **`1.1.0` setting up your own cloud, tested on the PC only** | Public build against a test WebDAV server; address rule for `http://`; preset cards; Linux script with rclone, including an upload over HTTP. **Not tested:** public build on a console, Windows script, macOS, real Yandex Disk, `.local` names on the PS5, upload from a console to a computer over HTTP |
| **`1.0.0` on a 12.40 console, from a PC browser** | Starts; `/api/state` reports `1.0.0`; version badge shown; the check of GitHub releases answers "no releases yet" and shows no banner. A real new-release notice has not been seen (no release is published); comparison, caching, offline cases and the banner are covered by PC tests. Not checked in the PS5 browser |
| **Home build `0.34.44` on a 12.40 console, from a PC browser** | New page loads; game cards with save time; Installed and Cloud Only filters; Russian. Card menu and translation of the other pages tested on the PC only. Not checked in the PS5 browser; no backup, upload or restore started from the new page |
| **Home build `0.34.43` on a 12.40 console** | Dashboard starts and answers `/api/state`; the home-screen tile is registered (`sceAppInstUtilAppInstallAll`) and listed in `app.db` under Media; not registered again on the next start; the call opening the PS5 browser reports success |
| **Home-screen tile, not yet checked** | How the tile looks on screen and whether pressing it opens the dashboard; the page opened in the browser; other firmware. `0.34.41` did not start on 12.40 |
| **Firmware** | Tested on 7.00, 11.40, and 12.40 (home build). Other firmware from 1.00 to 13.60 is supported by the SDK but not yet tested |
| **Live memory editor (`0.34.0`–`0.34.23`)** | Implemented with host memory-file and HTTP fixtures; PS5 in-game verification pending. Freeze is disabled on console since `0.34.11` after crashes on 11.40 |

See [CHANGELOG.md](CHANGELOG.md) for per-version verification details.

---

### 📁 Storage, Privacy & Safety

- Everything PSSaveCloud stores on the PS5 lives in `/data/pscloud/` (see [docs/where-files-live.md](docs/where-files-live.md)). Original saves in `/user/home/<profile>/` are only modified on explicit Restore/Replace when the game is closed, with a rollback copy preserved first.
- The dashboard on port `8082` has **no login password** — never expose ports `8082` or `8083` to the internet.
- Cloud transfers use **HTTPS** with TLS certificate verification. Plain HTTP is allowed only to a private address or `.local` name on your home network, where the password and saves travel unencrypted (optional AES-256 encryption protects the backups). Anyone who can open the dashboard can change where backups go in a build without a built-in server.

---

### ⚖️ License

PSSaveCloud is licensed under the [GNU General Public License v3.0](LICENSE) (GPL-3.0).

---

<a id="русский"></a>

## 🇷🇺 Русский

**PSSaveCloud** — это автономный ELF-payload для взломанной PS5 (jailbreak), который поднимает
удобный веб-интерфейс в вашей домашней сети. Проект является форком
[bc160201983/ps5-cloud-save](https://github.com/bc160201983/ps5-cloud-save) (на базе `0.34.28`),
адаптированным под работу с **вашим собственным WebDAV-хранилищем** (ПК, NAS, Nextcloud, Яндекс.Диск или Koofr) — без
собственного входа в Google (Google Drive доступен через Koofr). Консоль сама не обновляется: панель в вашем браузере только проверяет на GitHub, вышла ли новая версия.

На ПК или телефон ничего устанавливать не нужно: соберите и отправьте `pscloud-dashboard.elf` на
консоль, откройте `http://<IP-вашей-PS5>:8082` в любом браузере и управляйте сохранениями с компьютера,
планшета или смартфона.

Основные возможности PSSaveCloud:

- **Сообщение о новой версии.** Версия показана рядом с логотипом. Браузер раз в несколько часов проверяет [релизы на GitHub](https://github.com/axotk1k1/PSSaveCloud/releases) и показывает баннер, когда выходит новая; кнопка **Проверить обновления** — в настройках облака. Ничего не скачивается и не устанавливается;
- **Интерфейс на английском и русском**: карточки игр с обложками, числом слотов и временем последнего сохранения; фильтры «Все игры», «Установленные», «Только в облаке» (игра не установлена, но бэкап есть на PS5); быстрые действия в меню **•••**. Язык переключается кнопкой с флагом;
- Ярлык **PSSaveCloud** (`PSSC00001`) в разделе **Мультимедиа** и тихий запуск: при старте PSSaveCloud работает в фоне и показывает только уведомление, окно на экране не открывается, поэтому автозагрузка не мешает. Панель открывается плиткой в любой момент. Чтобы браузер PS5 открывал её при запуске (но не поверх игры), включите **Настройки облака → Открывать окно на PS5 при запуске**. Пустой файл `/data/pscloud/no-browser` из прежних версий не даёт открывать окно, пока переключатель не включён. Чтобы страница открылась, payload должен быть запущен. Перед регистрацией копии системных баз приложений сохраняются в `/data/pscloud/`;
- Автоматическое резервное копирование при закрытии игры или каждую ночь по расписанию;
- Хранение версий на своём ПК, своём WebDAV-сервере (`rclone`, Nextcloud, NAS) или Яндекс.Диске с опциональным шифрованием AES-256;
- **Синхронизация между двумя PS5** — напрямую по локальной сети или через ваше облако;
- Перенос сохранений между консолями, прошивками и регионами одной игры;
- **Перенос сохранений в другой профиль той же PS5** *(бета, на консоли ещё не проверено)*: на вкладке **Перенос в другую игру** выберите **Целевой профиль**, игру и слоты. Имеющееся сохранение целевого профиля сохраняет свои сведения и ключи и получает только файлы игры, поэтому остаётся его сохранением. Новое сохранение привязывается к целевому профилю и аккаунту, записанному за ним на PS5. Целевой профиль должен хотя бы раз запустить игру; на прошивках 12.40 и 13.60 новое сохранение делается копией одного из его сохранений. Прежние сохранения остаются для отката. Игра, хранящая аккаунт внутри самих данных сохранения, всё равно может его не принять;
- Копирование резервных копий на exFAT USB-накопитель и восстановление с него;
- Просмотр занятого места в `/data/pscloud` и безопасная очистка старых копий.

---

### 💾 Сохранения на свой ПК или Яндекс.Диск за 2 минуты

Это для **публичной сборки** (собранной без пароля). Сборка со встроенным сервером только показывает его.

```mermaid
flowchart LR
    PS5["🎮 PS5<br/>PSSaveCloud"] -- "http:// по домашней Wi-Fi/LAN" --> PC["💻 Ваш ПК<br/>скрипт pc-server → папка PS5_Saves"]
    PS5 -- "https:// через интернет" --> YA["☁️ Яндекс.Диск<br/>папка PS5Backups"]
    PHONE["📱 Браузер<br/>http://IP-PS5:8082"] -. "настроить один раз" .-> PS5
```

**💻 Мой ПК**

1. Откройте на ПК `http://<IP-PS5>:8082`, зайдите в **Настройки облака → Мой ПК** и нажмите **Скачать скрипт для Windows** (или **для Linux или macOS**). Пароль со страницы уже внутри. Те же скрипты лежат в [`pc-server/`](pc-server/).
2. Запустите: двойной щелчок по `.bat` в Windows или `sh pssavecloud-start-linux-mac.sh`. Нажмите Enter, чтобы оставить предложенную папку. Нужен [rclone](https://rclone.org/downloads/); в Windows скрипт сам предложит скачать официальную portable-версию. Если спросит брандмауэр, разрешите **частные сети**. Сообщения скрипта — на английском.
3. Замените на странице пример IP-адреса на тот, что показан в окне скрипта, и нажмите **Сохранить и проверить**.

Пока PS5 выгружает сохранения, окно скрипта должно быть открыто. Обычный HTTP не шифруется: используйте его только в доверенной домашней сети. Закрепите за ПК постоянный IP в роутере, чтобы он не менялся.

**☁️ Яндекс.Диск**

1. Создайте **пароль приложения** для WebDAV (файлы) на [id.yandex.ru/security/app-passwords](https://id.yandex.ru/security/app-passwords). Пароль от почты не подойдёт.
2. **Настройки облака → Яндекс.Диск**: введите логин и пароль приложения, нажмите **Сохранить и проверить**.

**🇪🇺 Koofr (в том числе мост к Google Drive, OneDrive, Dropbox)** *(с настоящим аккаунтом не проверялось)*

1. Для Google Drive, OneDrive или Dropbox сначала подключите его в аккаунте Koofr.
2. Создайте пароль приложения: [app.koofr.net](https://app.koofr.net) → Preferences → Password → App passwords.
3. **Настройки облака → Koofr**: выберите хранилище, введите e-mail Koofr и пароль приложения, нажмите **Сохранить и проверить**. Если вы переименовали хранилище в Koofr, измените адрес в разделе **Дополнительно**.

**⚙️ Свой WebDAV (Nextcloud, NAS)**: адрес папки (`https://…` или `http://…` в домашней сети), логин и пароль.

---

### ✨ Возможности

- **Своё облако двумя способами.** При сборке с `HOME_PASS` адрес, логин, пароль и (опционально) `home-ca.pem` вшиваются в ELF. При сборке без пароля (`--public`) ваш ПК, Яндекс.Диск, Koofr или любой WebDAV настраиваются на странице настроек облака. Обычный `http://` принимается только в домашней сети. Google Drive и самообновления нет.
- **Бэкап при закрытии игры.** PSSaveCloud отслеживает реальное закрытие игры (не путая его с автосохранениями), делает копию и показывает уведомление на экране PS5. Это касается и игры, уже открытой на момент запуска PSSaveCloud. У каждой игры свой переключатель, он хранится на консоли; если он выключен, об этом скажут главная страница и уведомление.
- **Массовый и ночной бэкап.** Резервное копирование всех игр одной кнопкой или автоматически ночью в выбранный час. Неизменённые сохранения пропускаются.
- **Понятные названия слотов.** Отображаются системные названия PS5 (например, `"Slot 1 [Auto] A Debt Repaid"`) и обложки/иконки слотов.
- **Синхронизация двух PS5.** Свяжите профили на двух консолях и видите статус каждой игры (*Синхронизировано*, *Эта PS5 новее*, *Другая PS5 новее*, *Изменено на обеих* и т.д.), с синхронизацией в один клик по локальной сети или через WebDAV.
- **Передача и перенос сохранений в другой регион** *(home build, beta)*. Экспорт/импорт прогресса в ZIP с сохранением ключей принимающей консоли, а также перенос слотов между разными Title ID (регионами) одной игры через наглядный выбор карточек. На прошивках 12.40 и 13.60 новые слоты создаются копированием существующего слота игры *(на консоли пока не подтверждено)*.
- **Архивы GarlicMgr с ПК** *(beta, на консоли пока не проверено)*. Блок **Загрузить бэкап с ПК** на вкладке «Бэкап» принимает также `PPSAxxxxx_saves_dec.zip` и `PPSAxxxxx_saves.zip` от [GarlicMgr](https://github.com/earthonion/garlic-savemgr) и сам определяет формат. Выберите, чьи сохранения (по аккаунту), профиль-получатель и для каждого сохранения — какой слот заменить или создать новый; сохранения другого региона игры тоже переносятся. Сначала проверка на временной копии, затем запись с копией для отката; существующие слоты сохраняют свои ключи и владельца, новые привязываются к профилю-получателю. Зашифрованный `_saves.zip` открывается только на той PS5, где он снят; с другой PS5 используйте дешифрованный экспорт.
- **Редактирование сохранений и памяти игры** *(beta)*. Поиск и изменение чисел в сохранениях или памяти запущенной игры, сохранение профилей редактирования, пересчёт контрольных сумм и откат при ошибке (Freeze на консоли отключён с `0.34.11` после вылетов на 11.40; редактирование памяти и профили ожидают проверки в игре на PS5).
- **Шифрование AES-256-GCM.** При включении все загрузки в облако шифруются вашим паролем ещё на PS5.
- **Поддержка USB.** Копирование отдельных или всех бэкапов на exFAT-флешку и восстановление обратно без дубликатов.
- **Остановка из браузера** *(home build)*. Кнопка **Завершить процесс** корректно останавливает PSSaveCloud и освобождает порт `8082` без перезагрузки PS5 (блокируется во время записи или выгрузки бэкапов).
- **Безопасность по умолчанию.** Восстановление и замена выполняются только при закрытой игре после проверки на временной копии, а текущий сейв всегда сохраняется в папку отката (`rollback`).

---

### 🚀 Быстрый старт и сборка

#### Что понадобится
- Взломанная PS5 (прошивки 1.00–13.60, поддерживаемые [PS5 Payload SDK](https://github.com/ps5-payload-dev/sdk)) с запущенным ELF-загрузчиком на порту `9021`
- Linux-окружение для сборки: `clang-18`, `lld-18`, `python3`, `curl`, `unzip` и установленный PS5 Payload SDK (с библиотеками curl/OpenSSL) в `/opt/ps5-payload-sdk` (`PS5_PAYLOAD_SDK`)
- Место для сохранений: ваш ПК (см. выше), Яндекс.Диск или WebDAV-сервер (`rclone serve webdav`, Nextcloud, NAS)

#### Скачать готовую сборку

Возьмите `pscloud-dashboard.elf` из [последнего релиза](https://github.com/axotk1k1/PSSaveCloud/releases/latest), сверьте его с `SHA256SUMS.txt` и переходите к шагу 4 ниже. Пароля внутри нет: облако настраивается на странице настроек облака. Собирать самому нужно, только чтобы что-то изменить или вшить свой сервер.

#### Сборка `pscloud-dashboard.elf`

**Публичная сборка (без пароля внутри, облако настраивается в браузере):** выполните `scripts/build-home.sh --public` и переходите к шагу 4. Такой ELF можно передавать другим.

**Сборка со своим сервером внутри:**
1. Создайте файл `home.env` (добавлен в `.gitignore`) или задайте переменные окружения:
   ```bash
   export HOME_URL="https://your-server.local:8091/PS5Backups"
   export HOME_USER="ps5"
   export HOME_PASS="your-strong-webdav-password"
   ```
2. *(Опционально)* Если сервер использует самоподписанный сертификат, положите его в `ps5/home-ca.pem` (или передайте `HOME_CA=/path/to/cert.pem`) — он будет добавлен в встроенное хранилище доверенных сертификатов.
3. Соберите payload:
   ```bash
   scripts/build-home.sh
   # или вручную:
   make -C ps5 dashboard HOME_URL="$HOME_URL" HOME_USER="$HOME_USER" HOME_PASS="$HOME_PASS"
   ```
   > ⚠️ **Важно по безопасности:** `HOME_PASS` вшивается внутрь `ps5/pscloud-dashboard.elf` в открытом виде. Храните собранный `.elf` приватно (`chmod 600`) и никогда не публикуйте его в Git.
4. Отправьте `ps5/pscloud-dashboard.elf` на PS5 (порт `9021`):
   ```bash
   python3 tools/send_payload.py <IP-PS5> ps5/pscloud-dashboard.elf
   ```
5. Откройте `http://<IP-PS5>:8082` в браузере в вашей локальной сети.
6. *(Опционально)* Добавьте `pscloud-dashboard.elf` в автозагрузчик на PS5 (например, ProsperoMgr → Payloads → Settings → Autoloader).

#### Тесты и предпросмотр интерфейса на ПК
- Запуск хост-тестов (Linux, `libcurl`, `libcrypto`, `libsqlite3`):
  ```bash
  make test
  python3 -m unittest tests.test_shutdown
  ```
  *(Примечание: часть тестов от исходного проекта рассчитана на выбор провайдеров, Google Drive и автообновление, которые отключены в этом форке.)*
- Предпросмотр интерфейса в браузере с демо-играми:
  ```bash
  python3 tools/preview_dashboard.py 8086 --demo
  ```

---

### 🧪 Статус проверки

| Категория | Что проверено |
|---|---|
| **Проверено на консолях (7.00 и 11.40)** | Бэкапы и выгрузка в облако; бэкап при закрытии игры; перенос между 7.00 и 11.40 (*Marvel's Wolverine* загрузилась в игре); читаемые названия слотов; просмотр хранилища; поиск второй PS5 в сети |
| **Проверено на консолях частично** | Создание контейнера сохранения и добавление слота в базу сохранений PS5 (тестовые payload на 7.00 и 11.40); `keystone` игр совпадают между консолями |
| **Проверено только автотестами** | Полная синхронизация/отправка между двумя консолями; сравнение времени по слотам; создание отсутствующих слотов для неустановленных/незапускавшихся игр; редактор значений в сохранении; быстрая проверка выгрузки по размеру; шифрование с реальным облаком; USB-накопители; ночной бэкап; режим покоя |
| **Home build на консоли 12.40** | Запуск панели; бэкап при закрытии игры; ручной бэкап и выгрузка игры на домашний WebDAV-сервер; перенос сохранения из `PPSA08332` в существующий слот `PPSA08329` с загрузкой в *God of War Ragnarök* (`0.34.34`); перенос нескольких сейвов в слоты, созданные игрой |
| **Известные ограничения / Не работает** | Созданные копированием сейвы (`0.34.37`) не отображались в *God of War Ragnarök* на 12.40; причина (права доступа к файлам) найдена и исправлена в `0.34.39` (проверка в игре ожидается). На 12.40 и 13.60 создание новых контейнеров даёт меньший размер; в `0.34.37` межрегиональный перенос копирует существующий слот (не проверено на консоли), а обычный Share новые слоты там не создаёт |
| **Home build `0.34.40` (только ПК-тесты)** | Бэкап слота без игровых файлов; перенос между регионами для других игр; создание недостающих слотов (включая копирование на 12.40); новый экран выбора сохранений; остановка через **Завершить процесс** |
| **Публичный ELF релиза `1.4.0`** | Собран из публичного кода без пароля. **Этот ELF на консоли не запускался** |
| **Архивы GarlicMgr `1.4.0` (только ПК-тесты)** | Определение формата, разделение по профилям (аккаунтам), дешифрованные и зашифрованные архивы, импорт в другой профиль и другой регион с перепривязкой `account_id`/`user_id`, сохранение `sce_sys` получателя, предупреждение о keystone, копия для отката, сообщение для зашифрованного архива с другой PS5, сценарий страницы в headless Chromium (EN и RU). **На консоли и в игре не проверялось**; открытие зашифрованного контейнера проверено только в симуляции |
| **Все слоты сохранений `1.4.0`, домашняя сборка на консоли 12.40** | Запускается как `1.4.0`; `/api/games` выдаёт 278 слотов без обрезки на 256; у *GTA VI* (`PPSA38500`) видны все 10 слотов, включая `SAVEDATASARC0000`–`0006`, `sce_bu_*` скрыты. Бэкап и перенос этих слотов там не запускались |
| **Публичный ELF релиза `1.3.0`** | Собран из публичного кода без пароля. **Этот ELF на консоли не запускался** |
| **Перенос в другой профиль `1.3.0` (только ПК-тесты)** | Перенос в другой профиль и другой регион, привязка нового слота к целевому профилю, отказы, копия для отката, импорт в другой профиль, сценарий на странице в браузере ПК. **Сам перенос на консоли и в игре не проверялся** |
| **Домашняя сборка `1.3.0` на консоли 12.40** | Запускается и сообщает `1.3.0` без открытия браузера PS5 (по журналу); `/api/users` читает реестр пользователей PS5: три профиля с тремя разными аккаунтами, один профиль без аккаунта. Проверка и перенос сохранений там не запускались |
| **Публичный ELF релиза `1.2.2`** | Собран из публичного кода без пароля. **Этот ELF на консоли не запускался** |
| **Домашняя сборка `1.2.2` на консоли 12.40** | Запускается и сообщает `1.2.2`; в журнале: ярлык уже зарегистрирован, **браузер PS5 при запуске не открывается**; панель отвечает на порту `8082`; новая настройка читается как выключенная; сохранение **Разрешить второй PS5 обновлять сохранения** отвечает HTTP 200 и пишет `remote.conf` (сохранено «выключено»; включение не проверялось). **Ещё не проверено на экране:** что окно не появляется, и открытие панели плиткой |
| **Переключатель запуска `1.2.2` (только ПК-тесты)** | По умолчанию выключен, сохраняется после перезапуска, старый файл `no-browser` учитывается, EN и RU. Включение и открытие браузера при запуске **на консоли не проверялось** |
| **Публичный ELF релиза `1.2.1`** | Собран из публичного кода без пароля. **Этот ELF на консоли не запускался** |
| **Домашняя сборка `1.2.1` на консоли 12.40** | Запускается и сообщает `1.2.1`; ручной бэкап и автобэкап после закрытия *Grand Theft Auto VI* выгружены на домашний WebDAV-сервер, хеши там совпадают |
| **Исправления `1.2.1` (только ПК-тесты)** | Выключенный переключатель игры виден на главной и после закрытия приходит уведомление; включение во время игры; бэкап игры, уже открытой при запуске. **На консоли ещё не наблюдалось** |
| **Публичный ELF релиза `1.2.0`** | Собран из публичного кода без пароля; автотесты проходят. **Этот ELF на консоли не запускался** |
| **Домашняя сборка `1.2.0` на консоли 12.40, из браузера ПК** | Запускается и сообщает `1.2.0`; сохранённые настройки не изменились; показан встроенный сервер; **Проверить подключение** проходит по HTTPS |
| **Карточка Koofr `1.2.0` (только ПК-тесты)** | Карточка, список хранилищ, перевод, сохранение адреса с `%20`. **Не проверено:** настоящий аккаунт Koofr, а также Google Drive, OneDrive и Dropbox через него |
| **Встроенное облако `1.1.0` на консоли 12.40, из браузера ПК** | Запускается, сообщает `1.1.0` и `builtin_cloud: true`; сохранённые настройки не изменились; на странице показан встроенный сервер; **Проверить подключение** проходит по HTTPS (HTTP 207) |
| **Настройка своего облака `1.1.0` (только ПК-тесты)** | Публичная сборка с тестовым WebDAV-сервером; правило для `http://`; карточки выбора; Linux-скрипт с rclone, включая выгрузку по HTTP. **Не проверено:** публичная сборка на консоли, скрипт Windows, macOS, настоящий Яндекс.Диск, имена `.local` на PS5, выгрузка с консоли на ПК по HTTP |
| **`1.0.0` на консоли 12.40, из браузера ПК** | Запускается; `/api/state` сообщает `1.0.0`; значок версии виден; проверка релизов GitHub отвечает, что релизов нет, баннер не показывается. Настоящее уведомление о новой версии не наблюдалось (релизов нет); сравнение версий, кэш, отсутствие сети и баннер покрыты ПК-тестами. В браузере PS5 не проверялось |
| **Home build `0.34.44` на консоли 12.40, из браузера ПК** | Новая страница загружается; карточки игр со временем сохранения; фильтры «Установленные» и «Только в облаке»; русский язык. Меню карточки и перевод остальных страниц проверены только на ПК. В браузере PS5 не проверялось; бэкап, выгрузка и восстановление с новой страницы не запускались |
| **Home build `0.34.43` на консоли 12.40** | Панель запускается и отвечает на `/api/state`; ярлык зарегистрирован (`sceAppInstUtilAppInstallAll`) и записан в `app.db` в разделе «Мультимедиа»; при следующем запуске повторной регистрации нет; вызов открытия браузера PS5 завершается успешно |
| **Ярлык на главном экране, ещё не проверено** | Вид плитки на экране и открытие панели по нажатию; отображение страницы в браузере; другие прошивки. `0.34.41` на 12.40 не запускалась |
| **Прошивки** | Проверено на 7.00, 11.40 и 12.40. Остальные прошивки от 1.00 до 13.60 поддерживаются SDK, но не тестировались |
| **Live-редактор памяти (`0.34.0`–`0.34.23`)** | Реализован и покрыт хост-тестами; проверка в реальных играх на PS5 не завершена. Заморозка (Freeze) отключена на консоли с `0.34.11` после вылетов на 11.40 |

Подробная история изменений и проверок — в [CHANGELOG.md](CHANGELOG.md).

---

### 📁 Хранение файлов и безопасность

- Все данные PSSaveCloud на PS5 находятся в `/data/pscloud/` (подробнее: [docs/where-files-live.md](docs/where-files-live.md)). Оригинальные сохранения в `/user/home/<profile>/` не изменяются, кроме подтверждённого восстановления при закрытой игре (с предварительным сохранением отката).
- Веб-панель на порту `8082` работает **без пароля** — используйте её только в доверенной домашней сети и никогда не открывайте порты `8082` и `8083` в интернет.
- Передача в облако идёт по **HTTPS** с проверкой TLS-сертификата. Обычный HTTP разрешён только для частного адреса или имени `.local` в домашней сети — пароль и сейвы там идут без шифрования (бэкапы защищает опциональный AES-256). В сборке без встроенного сервера адрес бэкапов может изменить любой, кто открывает панель.

---

### ⚖️ Лицензия

PSSaveCloud распространяется по лицензии [GNU General Public License v3.0](LICENSE) (GPL-3.0).
