<p align="center">
  <img src="PSSaveCloud.jpg" alt="PSSaveCloud" width="220"/>
</p>

<h1 align="center">PSSaveCloud</h1>

<p align="center">
  <b>Back up, share and sync your PS5 game saves from any browser — with your own private WebDAV cloud.</b><br/>
  <sub>Резервное копирование, перенос и синхронизация сохранений PS5 через браузер — со своим приватным WebDAV-облаком.</sub>
</p>

<p align="center">
  <a href="#english">English</a> · <a href="#русский">Русский</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-0.34.40-8b7bff?logo=github&logoColor=white" alt="Version 0.34.40"/>
  <img src="https://img.shields.io/badge/PS5-jailbroken%201.00--13.60-4fc3ff?logo=playstation&logoColor=white" alt="For jailbroken PS5"/>
  <img src="https://img.shields.io/badge/WebDAV-HTTPS%20%2B%20AES--256-34d399" alt="HTTPS WebDAV + AES-256"/>
</p>

---

<a id="english"></a>

## 🇬🇧 English

**PSSaveCloud** runs as a single ELF payload on an already-jailbroken PS5 and serves its whole
interface over your home network. Forked from
[bc160201983/ps5-cloud-save](https://github.com/bc160201983/ps5-cloud-save) (base `0.34.28`) and
adapted for a dedicated self-hosted HTTPS WebDAV server with no external cloud, Google Drive, or
GitHub update calls.

There is nothing to install on your PC or phone. Build or send `pscloud-dashboard.elf` to the
console, open `http://<PS5-IP>:8082` in a browser on the same network, and manage your saves from
a desktop, tablet or phone.

PSSaveCloud brings together everything you need to keep your progress safe:

- Back up every game's saves, automatically when you close a game or every night;
- Keep versions in your own private HTTPS WebDAV server (rclone, Nextcloud, NAS, etc.), optionally encrypted (AES-256);
- **Sync between two PS5s**, over your home network or through your WebDAV cloud;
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

### ✨ Features

- **Private self-hosted WebDAV build.** Server URL, user, password and optional custom CA certificate (`home-ca.pem`) are compiled into `pscloud-dashboard.elf`. External cloud provider pickers, Google Drive, and GitHub self-update requests are removed so the payload talks only to your own network/server.
- **Back up when you close a game.** PSSaveCloud notices when a game has really closed (not just between autosaves) and backs it up, with a notification on the PS5. The per-game switch is remembered in browser `localStorage`.
- **Back up all games** in one go, or **every night** at the hour you choose. Unchanged saves are skipped.
- **Readable save names.** Slots show the PS5's own labels, like `"Slot 1 [Auto] A Debt Repaid"`, with each slot's picture.
- **Sync between your PS5s.** Link your profile on each console, then every game shows *In sync*, *This PS5 is newer*, *Your other PS5 is newer*, *Both changed*, *Only on this PS5* or *Other PS5 not reachable*.
  - **Over your home network**, no cloud needed: *Find on my network*, then sync.
  - **Get the newer save** or **Send to my other PS5** with one button.
  - **Sync this game**, per game: backs it up on close and brings newer progress over automatically.
- **Share saves with anyone.** Export a game's progress as a ZIP and receive one from another PS5. Only the progress is shared, and the receiving console keeps its own save keys.
- **Write saves this PS5 does not have yet** *(experimental)*. Missing slots are created the way the console creates saves, even when the game is not installed or was never played on this profile. Firmware 12.40 and 13.60 cannot create full-sized containers this way; there the game has to create the slots first.
- **Move saves to another region** *(home build, beta)*. Put a save of the same game under another title ID, choosing slots from a visual picker: each replaces an existing save or becomes a new one after checking the game key. On 12.40 and 13.60 a new save is created by copying an existing slot *(not yet confirmed in-game on a console)*.
- **Change values in a save & running game** *(beta)*. Find numbers in saves or running game memory, narrow them down, save named edit profiles, queue changes with checksum repair and rollback copies, or freeze values in live memory (Freeze is disabled on console since `0.34.11` after crashes on 11.40; live memory editing and portable edit profiles await PS5 in-game verification).
- **Encryption.** Optionally lock everything you upload with your own password (AES-256-GCM) before it leaves the console.
- **USB drives.** Save a game to an exFAT USB drive, copy all backups, and restore from it. Duplicate copies are skipped.
- **Stop from the browser** *(home build)*. **Завершить процесс** cleanly stops PSSaveCloud on the PS5 and frees port `8082` without rebooting; refused while saves are being written or uploaded.
- **Storage visibility & safe restore.** Everything PSSaveCloud keeps lives in `/data/pscloud`. Restores and replaces only run on a closed game, after verifying a temporary copy, and always preserve a rollback backup.

---

### 🚀 Getting started & Building

#### Prerequisites
- Jailbroken PS5 (firmware 1.00–13.60 supported by [PS5 Payload SDK](https://github.com/ps5-payload-dev/sdk)) with an ELF loader on port `9021`
- Linux build environment with `clang-18`, `lld-18`, `python3`, `curl`, `unzip`, and the PS5 Payload SDK (with curl/OpenSSL libraries) at `/opt/ps5-payload-sdk` (`PS5_PAYLOAD_SDK`)
- An HTTPS WebDAV server (e.g. `rclone serve webdav`, Nextcloud, Synology/QNAP NAS)

#### Build `pscloud-dashboard.elf`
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
| **Home build `0.34.40`, host tests only** | Backing up a slot without game files; moving saves to another region in other games; creating missing saves (including copy-based on 12.40); new save picker; stopping PSSaveCloud via **Завершить процесс** |
| **Firmware** | Tested on 7.00, 11.40, and 12.40 (home build). Other firmware from 1.00 to 13.60 is supported by the SDK but not yet tested |
| **Live memory editor (`0.34.0`–`0.34.23`)** | Implemented with host memory-file and HTTP fixtures; PS5 in-game verification pending. Freeze is disabled on console since `0.34.11` after crashes on 11.40 |

See [CHANGELOG.md](CHANGELOG.md) for per-version verification details.

---

### 📁 Storage, Privacy & Safety

- Everything PSSaveCloud stores on the PS5 lives in `/data/pscloud/` (see [docs/where-files-live.md](docs/where-files-live.md)). Original saves in `/user/home/<profile>/` are only modified on explicit Restore/Replace when the game is closed, with a rollback copy preserved first.
- The dashboard on port `8082` has **no login password** — never expose ports `8082` or `8083` to the internet.
- Cloud transfers require **HTTPS** with TLS certificate verification enabled.

---

<a id="русский"></a>

## 🇷🇺 Русский

**PSSaveCloud** — это автономный ELF-payload для взломанной PS5 (jailbreak), который поднимает
удобный веб-интерфейс в вашей домашней сети. Проект является форком
[bc160201983/ps5-cloud-save](https://github.com/bc160201983/ps5-cloud-save) (на базе `0.34.28`),
адаптированным под работу с **собственным приватным HTTPS WebDAV-сервером** — без сторонних облаков,
Google Drive и запросов обновлений на GitHub.

На ПК или телефон ничего устанавливать не нужно: соберите и отправьте `pscloud-dashboard.elf` на
консоль, откройте `http://<IP-вашей-PS5>:8082` в любом браузере и управляйте сохранениями с компьютера,
планшета или смартфона.

Основные возможности PSSaveCloud:

- Автоматическое резервное копирование при закрытии игры или каждую ночь по расписанию;
- Хранение версий на вашем собственном HTTPS WebDAV-сервере (`rclone`, Nextcloud, NAS и др.) с опциональным шифрованием AES-256;
- **Синхронизация между двумя PS5** — напрямую по локальной сети или через ваше облако;
- Перенос сохранений между консолями, прошивками и регионами одной игры;
- Копирование резервных копий на exFAT USB-накопитель и восстановление с него;
- Просмотр занятого места в `/data/pscloud` и безопасная очистка старых копий.

---

### ✨ Возможности

- **Приватный WebDAV без лишних запросов.** Адрес сервера, логин, пароль и (опционально) собственный CA-сертификат (`home-ca.pem`) вшиваются при сборке `pscloud-dashboard.elf`. Выбор сторонних облаков, Google Drive и автообновление через GitHub удалены — payload общается только с вашей локальной сетью и сервером.
- **Бэкап при закрытии игры.** PSSaveCloud отслеживает реальное закрытие игры (не путая его с автосохранениями), делает копию и показывает уведомление на экране PS5. Переключатель для каждой игры запоминается в `localStorage` браузера.
- **Массовый и ночной бэкап.** Резервное копирование всех игр одной кнопкой или автоматически ночью в выбранный час. Неизменённые сохранения пропускаются.
- **Понятные названия слотов.** Отображаются системные названия PS5 (например, `"Slot 1 [Auto] A Debt Repaid"`) и обложки/иконки слотов.
- **Синхронизация двух PS5.** Свяжите профили на двух консолях и видите статус каждой игры (*Синхронизировано*, *Эта PS5 новее*, *Другая PS5 новее*, *Изменено на обеих* и т.д.), с синхронизацией в один клик по локальной сети или через WebDAV.
- **Передача и перенос сохранений в другой регион** *(home build, beta)*. Экспорт/импорт прогресса в ZIP с сохранением ключей принимающей консоли, а также перенос слотов между разными Title ID (регионами) одной игры через наглядный выбор карточек. На прошивках 12.40 и 13.60 новые слоты создаются копированием существующего слота игры *(на консоли пока не подтверждено)*.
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
- HTTPS WebDAV-сервер (например, `rclone serve webdav`, Nextcloud или NAS)

#### Сборка `pscloud-dashboard.elf`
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
| **Прошивки** | Проверено на 7.00, 11.40 и 12.40. Остальные прошивки от 1.00 до 13.60 поддерживаются SDK, но не тестировались |
| **Live-редактор памяти (`0.34.0`–`0.34.23`)** | Реализован и покрыт хост-тестами; проверка в реальных играх на PS5 не завершена. Заморозка (Freeze) отключена на консоли с `0.34.11` после вылетов на 11.40 |

Подробная история изменений и проверок — в [CHANGELOG.md](CHANGELOG.md).

---

### 📁 Хранение файлов и безопасность

- Все данные PSSaveCloud на PS5 находятся в `/data/pscloud/` (подробнее: [docs/where-files-live.md](docs/where-files-live.md)). Оригинальные сохранения в `/user/home/<profile>/` не изменяются, кроме подтверждённого восстановления при закрытой игре (с предварительным сохранением отката).
- Веб-панель на порту `8082` работает **без пароля** — используйте её только в доверенной домашней сети и никогда не открывайте порты `8082` и `8083` в интернет.
- Передача в облако работает только по **HTTPS** с проверкой TLS-сертификата.
