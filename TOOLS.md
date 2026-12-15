# PS5 exploit tools — inside this container

Enter the container from the hassio host:

```bash
C=$(sudo docker ps --format '{{.Names}}' | grep ps5_relapse)
sudo docker exec -it "$C" bash
```

The container runs with `host_network: true`, so it reaches the PS5 directly.
Set the console IP once: `export PS5_HOST=10.11.12.74` (DHCP reservation; change if
the PS5 ever gets a different IP).

## Tool inventory (`/app/tools/`)

| File | What it does | Source |
|---|---|---|
| `send_payload.py` | push an ELF to elfldr on PS5 port 9021 (env: PS5_HOST/PS5_PORT/PS5_PAYLOAD) | this repo |
| `shsrv-ps5.elf` | telnet-like shell on PS5 port **2323** | ps5-payload-dev/shsrv |
| `kstuff.elf` (v1.6.7) | kernel patch enabling **fpkg** installs (1.15+ needed above FW 11.60) | EchoStretch/kstuff |
| `etaHEN-2.5B.bin` | homebrew enabler + package installer | etaHEN/etaHEN |
| `ps5-app-dumper_v2.10.elf` | dumps the inserted **disc** to a USB drive; web UI on PS5 :8081 | EchoStretch/ps5-app-dumper |
| `ftpsrv-ps5.elf` | FTP server on PS5 port **2121** (full filesystem) | ps5-payload-dev/ftpsrv |
| `websrv-ps5.elf` | HTTP **file manager** on PS5 port **8084** | ps5-payload-dev/websrv |
| `webkit-autoloader-installer_v0.8.4.elf` | installs the WebKit Autoloader pkg onto the console | itsPLK/ps5-webkit-autoloader |
| `pldmgr_v0.6.3.elf` | Payload Manager (web UI on :8084) to send payloads from a browser | itsPLK/ps5-payload-manager |
| `ps5debug-NG_v1.3.2.elf` | enables the debug settings menu | Pharaoh2k/ps5debug-NG |
| `CheatRunner_v0.18.1.elf` | game trainers/cheats | notmaj0r/CheatRunner |
| `ps5-backpork.elf` | load PS4 fpkgs on PS5 | BestPig/BackPork |
| `klogsrv-ps5.elf` | kernel log server | ps5-payload-dev/klogsrv |
| `elfldr-ps5-generic.elf` | fallback ELF loader if the bundled `elfldr-ps5-1360.elf` fails | ps5-payload-dev/elfldr |
| `ps5-firmware-pin/` | pin/unpin/downgrade scripts (talk to shsrv :2323) | lvndry/ps5-firmware-pin |

Not bundled (download when needed): ItemzFlow `.pkg` from
https://pkg-zone.com/details/ITEM00001 (backup manager UI), ps5upload phone/PC app
(github.com/phantomptr/ps5upload), websrv homebrew emulator zips (CrispyDoom,
DevilutionX, EDuke32, FBNeo, ... in ps5-payload-dev/websrv releases),
`replace_icon.elf` / `themes_ps.elf` (Master-s/PS5-Payloads releases).

## Per-boot routine

```bash
export PS5_HOST=10.11.12.74
# PS5: open User's Guide (manuals.playstation.net -> this host via nginx),
# accept the self-signed cert, wait for "elfldr is listening on 9021"
nc -z -w 4 $PS5_HOST 9021 && echo "9021 OPEN" || echo "9021 CLOSED"
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/shsrv-ps5.elf
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/kstuff.elf     # BEFORE etaHEN
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/etaHEN-2.5B.bin
cd /app/tools/ps5-firmware-pin && python3 pin/ps5-fw-pin.py --host $PS5_HOST
```

13.40 kernel stage is flaky: on `unexpected oid state` or a hang at `checking aio
groups`, hard-reset the PS5 (hold power ~10 s) and retry.

## Backup & load your own disc games — exact folders

- **Dumping**: `ps5-app-dumper` writes **only to a USB drive plugged into the PS5**
  (exFAT). Send the elf, then open its web UI from any browser at
  `http://$PS5_HOST:8081`, pick the running title + destination drive, Start.
  The dump lands as a per-title folder at the **USB root** (e.g.
  `/<usb>/CUSAxxxxx/`). It does not stream over the network.
- **Installing a dumped .fpkg**: put the `.fpkg` at the **root of an exFAT USB**
  stick and use etaHEN's package installer (or ItemzFlow's PKG installer).
  On internal storage, folder-format PS5 dumps go to **`/data/etaHen/games/`**,
  PS4 FPKGs / PS5 DLC FPKGs go to **`/data/etaHen/pkgs/`** (move them there with
  websrv/ftpsrv/shsrv).
- **File manager for the exFAT USB**: `websrv-ps5.elf` (HTTP file manager on
  **:8084**) — browse/move/delete files on internal storage and mounted USB
  (`/mnt/...`). `ftpsrv-ps5.elf` gives the same over FTP on **:2121**.
  `shsrv` (shell on :2323) also works: `telnet $PS5_HOST 2323`.
- After installing, the game appears on the home screen — launch it.
- **13.60 launch failure (`CE-100022-5`)**: single-file fpkg installs don't launch
  on 13.60 with old kstuff. Two fixes: (a) load `kstuff-ng-v1.04.elf` (FW 1.00–13.60,
  FPKG patch) and retry; (b) convert the fpkg to a **folder dump** with PKG Folderizer
  and mount it with `ShadowMountPlus_1.7beta11.elf`.
- **PKG Folderizer** (converts fpkg → ShadowMountPlus folder, runs ON the PS5):
  download `PPSA99180.zip` v01.101.000 from
  `github.com/desstannsoftware/ps5-pkg-folderizer/releases` (sha256
  `79f232e2067d6ff54ffc0a6758608c5220ae559d4b4c708d2ea8ae6a439dccb5`),
  extract, copy the `PPSA99180` **folder** to the USB root, then on the PS5 use
  websrv (:8084) to copy `/mnt/usbX/PPSA99180` → `/data/homebrew/PPSA99180`.
  Alternative without touching the USB: push the extracted folder straight to the
  console over FTP (ftpsrv :2121) into `/data/homebrew/PPSA99180` — e.g. from a Mac
  with python3 `ftplib` walking the local folder (209 files for v01.101.000).
  Needs kstuff + elfldr (9021) + ShadowMountPlus loaded. Then launch the
  **PKG Folderizer** app from the home screen, pick the game pkg, choose output
  drive/format (folder → `/data/etaHEN/games/` internal or `/mnt/usbX/etaHEN/games/`
  on USB), Start. When done, ShadowMountPlus picks the game up automatically.
  A copy of the zip is staged at `tools/homebrew/PPSA99180-01.101.000.zip`.

```bash
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/ps5-app-dumper_v2.10.elf
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/websrv-ps5.elf
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/ftpsrv-ps5.elf
```

## One-time: WebKit Autoloader + Payload Manager (auto-jailbreak at boot)

```bash
# once per console (after a successful jailbreak with kstuff+etaHEN loaded):
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/webkit-autoloader-installer_v0.8.4.elf
# it installs the autoloader pkg on the console; afterwards the exploit auto-runs
# at boot (User's Guide page) and can auto-load payloads listed in
# /data/ps5_autoloader/autoload.txt (add kstuff.elf + etaHEN-2.5B.bin there)
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/pldmgr_v0.6.3.elf
# Payload Manager web UI: http://$PS5_HOST:8084
```

## Other tools

```bash
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/ps5debug-NG_v1.3.2.elf   # debug settings menu
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/CheatRunner_v0.18.1.elf # trainers (needs a game running)
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/ps5-backpork.elf        # PS4 fpkgs
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/klogsrv-ps5.elf         # kernel logs
```

## Moving backups / PS5 Pro / factory reset

- fpkg backups are fake-signed: they install on **any** jailbroken PS5. Move `.fpkg`
  via USB (exFAT root) or FTP, install with etaHEN on the target console.
- Save data: Settings > Saved Data ... > Copy to USB (works without JB), or
  etaHEN/ItemzFlow save backup.
- PS5 Pro: Relapse covers PS5 + Pro on **7.00–13.60**; a new Pro must already be on
  ≤ 13.60 (14.x = no public exploit, no general downgrade). Never update it.
  New console = new IP -> update the DHCP reservation and PS5_HOST.
- Factory reset wipes /data (keep dumps on USB); firmware unchanged -> still
  jailbreakable; re-run the per-boot routine. The hassio side needs no changes.

## Firmware update protection (pfSense)

Console firmware updates are blocked at the DNS layer on pfSense:
**Services > DNS Resolver > Domain Overrides**: `update.playstation.net` ->
`127.0.0.2` (blocks every `*.update.playstation.net` host, PS3/PS4/PS5/Vita).
Game and controller updates use different hosts (`*.dl.playstation.net`, CDN) and
are NOT blocked. The pin script additionally deletes any downloaded
`/update/PS5UPDATE.PUP`. To disable the block: delete that domain override and
press Apply.

## Installing and running an .fpkg (game backup)

- A PS5 game backup is a **`.fpkg`** (fake-signed package). A `.pkg` is an official/
  homebrew package (e.g. ItemzFlow) — game backups are never `.pkg`. If a dump was
  misnamed `.pkg`, rename it to `.fpkg` (same container, magic `7F 43 4E 54`).
- **Where**: put the `.fpkg` at the **root of an exFAT USB stick**. (Folder-format
  dumps without a single .fpkg go to `/data/etaHen/games/` on the console instead —
  move them there with websrv :8084 / ftpsrv :2121.)
- **How**: PS5 jailbroken with **kstuff + etaHEN loaded** → open etaHEN's package
  installer (Settings → etaHEN / PKG prompt), pick the USB drive, install the `.fpkg`.
  ItemzFlow's PKG installer works too.
- **Run**: after install the game icon appears on the home screen — select and launch.
- Requirements: kstuff loaded (fpkg support; v1.15+ on FW > 11.60), game requires
  FW ≤ 13.40, enough free space on internal storage (or an external M.2).
- Tethered: after every full PS5 boot, re-run the User's Guide exploit and re-send
  kstuff + etaHEN before installing or launching fpkg.

## How "sending" a payload works + exact CLI commands

After the exploit succeeds, the PS5 runs the **ELF loader (elfldr)** listening on
**TCP 9021**. "Sending" a payload = open a TCP connection to `10.11.12.74:9021` and
stream the ELF file bytes; the loader maps the ELF into memory and executes it as a
new process on the console. Each payload then opens its own service (shsrv :2323,
ftpsrv :2121, websrv :8084, kstuff = fpkg support, etaHEN = homebrew enabler).

Inside the add-on container (from the hassio host):

```bash
C=$(sudo docker ps --format '{{.Names}}' | grep ps5_relapse)
sudo docker exec -it "$C" bash
export PS5_HOST=10.11.12.74

# 0. is the exploit up? (elfldr listening)
nc -z -w 4 $PS5_HOST 9021 && echo "9021 OPEN" || echo "9021 CLOSED"

# 1. send payloads — either with the helper (prints loader response):
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/shsrv-ps5.elf
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/kstuff.elf
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/etaHEN-2.5B.bin

#    ...or with plain nc (same thing on the wire):
# nc -w 5 $PS5_HOST 9021 < /app/tools/shsrv-ps5.elf

# 2. verify each service came up:
nc -z -w 4 $PS5_HOST 2323 && echo "shsrv OPEN" || echo "shsrv CLOSED"

# 3. use the shell (type commands after connecting):
nc $PS5_HOST 2323          # or: telnet $PS5_HOST 2323
#   e.g.: df -h /data   ls /user/app   cat /update/...   exit

# 4. pin the firmware over the shell:
cd /app/tools/ps5-firmware-pin && python3 pin/ps5-fw-pin.py --host $PS5_HOST
```

From any other LAN machine (Mac/PC) instead of the container, use the same commands
with the tools copied locally (e.g. from `hassio:/tmp/tools/new/ps5-exploit-host/tools/`)
or plain `nc`/`python3` — the PS5 only cares about the TCP stream to port 9021.

## Uninstalling a game/homebrew (PS5_Uninstaller)

- `tools/homebrew/PPSA99986-v0.1.18.zip` (Yahballon/PS5_Uninstaller, sha256
  `40d093c19450bf6c51da49b2560597cfda4b3fa260cb80307a971cc136882f67`): native
  homebrew that removes games/homebrew/USB pkg folders via `sceAppInstUtilAppUnInstall`.
- Install: extract, push the `PPSA99986` folder to `/data/homebrew/` over FTP
  (python3 ftplib walk, like the folderizer). Launch on the PS5 from the home
  screen, or via shsrv: `hbldr /data/homebrew/PPSA99986/eboot.bin`.
- Controls: D-pad up/down to select, L1/R1 switch category, X/Square to open the
  uninstall confirmation, confirm to delete. Use e.g. to remove a game whose
  downloaded update requires FW > console FW (then re-insert the disc to
  reinstall the base version).
