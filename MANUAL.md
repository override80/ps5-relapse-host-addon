# PS5 Jailbreak — Full Manual (Relapse exploit, FW 13.60)

Everything about this setup: what was done, how it works, current status, day-to-day
usage, backing up and loading your own discs, moving to a PS5 Pro, and rollback.

- Add-on repo: `github.com/override80/ps5-relapse-host-addon` (installed on hassio as
  `e6c4340c_ps5_relapse_host`, `boot: auto`)
- In-container docs: `/app/GUIDE.md`, `/app/TOOLS.md`, `/app/README.md`, this `MANUAL.md`
- Staging copy on hassio: `/tmp/tools/new/ps5-exploit-host/`

---

## 0. QUICK START — next time you plug the PS5 in (full chain)

**If the WebKit Autoloader pkg is installed** (autoload.txt = shsrv, kstuff,
etaHEN): just power on, wait ~60 s — the exploit auto-runs and payloads load;
HA sensors 9021/2323 turn on and the pin automation runs. Done.

**If not yet installed** (manual chain):

1. Power on the PS5 (wired if you want WoL). **Wait 30–60 s idle** after boot.
2. PS5: Settings → Guide and Tips, Health and Safety, Other Information →
   User's Guide → accept the self-signed cert → the page shows a **Jailbreak**
   button → press it → the exploit runs on the page (watch the scrolling log;
   it ends with **`elfldr is listening on port 9021`** and a payload menu).
   If the button appears to do nothing, the page reloaded to the same menu:
   that meant `run.html` was missing from the served site (fixed in add-on
   v1.6.1). Full on-PS5 log can be read afterwards from hassio:
   `curl -sk --resolve manuals.playstation.net:443:10.11.12.98 https://manuals.playstation.net/__log`
3. On hassio, inside the add-on container:
   ```bash
   C=$(sudo docker ps --format '{{.Names}}' | grep ps5_relapse)
   sudo docker exec -it "$C" bash
   export PS5_HOST=10.11.12.74

   # 0. exploit up? (elfldr listening on 9021)
   nc -z -w 4 $PS5_HOST 9021 && echo "9021 OPEN" || echo "9021 CLOSED"

   # 1. send payloads ("send" = stream the ELF bytes over TCP to port 9021;
   #    the loader on the PS5 maps and executes it)
   python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/shsrv-ps5.elf
   python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/kstuff.elf      # before etaHEN
   python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/etaHEN-2.5B.bin
   # plain-nc equivalent:  nc -w 5 $PS5_HOST 9021 < /app/tools/shsrv-ps5.elf

   # 2. verify the service came up
   nc -z -w 4 $PS5_HOST 2323 && echo "shsrv OPEN" || echo "shsrv CLOSED"

   # 3. shell on the console (type commands after connecting): nc $PS5_HOST 2323

   # 4. pin the firmware
   cd /app/tools/ps5-firmware-pin && python3 pin/ps5-fw-pin.py --host $PS5_HOST
   ```
4. Verify: `nc -z 10.11.12.74 9021` and `nc -z 10.11.12.74 2323` → OPEN; HA sensors on.
   ("Send" = stream the ELF's bytes over TCP to port 9021; the loader on the PS5
   maps and executes it. Full details: TOOLS.md "How sending a payload works".)
5. PS5 (once): Automatic Downloads → System Software and Apps → **Off**.
   Update screen ever appears → press ✕, never confirm.
6. Then: dump discs (§4), install/run fpkg (§5), FTP/websrv (§6).

**Reading the exploit log:** the page mirrors every log line to the host.
After a run, from the Mac:
```bash
curl -sk --resolve manuals.playstation.net:443:10.11.12.98 https://manuals.playstation.net/__log
# reset between runs: .../__log?clear=1
```
(or `sudo docker exec $C cat /app/relapse/exploit-log.txt` on hassio)

**If it fails** (kernel panic → force reboot; on PS5 press power **twice** to
restart after a panic): hard-reset, wait 30–60 s (or "warm the kernel": open and
close a game first), reopen the User's Guide, retry — a few attempts are normal.

**To automate fully later**: send `webkit-autoloader-installer_v0.8.4.elf` once,
put shsrv/kstuff/etaHEN in `/data/ps5_autoloader/autoload.txt`, keep the HA
payload automation disabled.

---

## 1. What this is

A **tethered** jailbreak of a PS5 (firmware **13.60** after the USB upgrade) using
the public **Relapse** exploit chain (WebKit browser bug + `aio_multi_wait` kernel
UAF). Relapse supports FW **7.00–13.60** on PS5 and PS5 Pro. The exploit page is
served from a Home Assistant add-on on the hassio server, fronted by the nginx
add-on under the hostname `manuals.playstation.net` — the URL the PS5 User's
Guide loads.

```
PS5 (10.11.12.74)
  │  User's Guide → https://manuals.playstation.net   (SNI = manuals.playstation.net)
  │  pfSense DNS host override: manuals.playstation.net → 10.11.12.98
  ▼
hassio:443  nginx add-on (core_nginx_proxy)
  │  custom server block: /usr/share/hassio/share/nginx/nginx_proxy/ps5-relapse.conf
  │  self-signed cert:   /usr/share/hassio/ssl/manuals_{fullchain,privkey}.pem
  ▼  proxy_pass http://10.11.12.98:8082
Relapse add-on container (host_network) → /app/relapse on host port 8082
```

## 2. Status quo

| Component | State |
|---|---|
| Add-on `ps5_relapse_host` | started, boot:auto; container `app_e6c4340c_ps5_relapse_host`; host ports 8082/8444 |
| nginx server block | `/usr/share/hassio/share/nginx/nginx_proxy/ps5-relapse.conf` (customize already enabled) |
| Self-signed cert | `/usr/share/hassio/ssl/manuals_fullchain.pem` + `manuals_privkey.pem`, CN=manuals.playstation.net |
| pfSense host override | id 7: `manuals.playstation.net → 10.11.12.98` (Services → DNS Resolver → Host Overrides) |
| pfSense update block | id 0: domain override `update.playstation.net → 127.0.0.2` (Domain Overrides) — blocks ALL Sony console firmware update servers; game/controller content hosts NOT blocked (verified) |
| PS5 | 10.11.12.74 (DHCP reservation `ps5`, MAC b4:1f:4d:f2:84:f8), FW 13.60, on pfSense DNS (NOT on the AdGuard list — see §9) |
| AdGuard Home | 10.11.12.98:53, upstream = pfSense (10.11.12.254); parental filter blocks the `playstation` service |
| Exploit log capture | page beacons each log line to `POST /__log`; read via `GET /__log` (addon v1.5.5+) |

Verify anytime: `curl -k --resolve manuals.playstation.net:443:10.11.12.98 https://manuals.playstation.net/`
→ PS5-Relapse page.

## 3. Day-to-day: jailbreak routine (redo after every full PS5 boot)

See §0 — same steps. Troubleshooting: `unexpected oid state`, hang at
`checking aio groups`, or panic → hard-reset (power ×2 after panic) → retry.
Guide shows 404 → add-on down (`ha apps info e6c4340c_ps5_relapse_host` on hassio).

## 4. Backing up your own disc games

Only dump discs you own. Keep the console offline (PSN requires FW 14.10).

1. Plug an **exFAT USB drive** into the PS5.
2. Send the dumper, drive it from any browser at `http://<ps5>:8081`:
   ```bash
   python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/ps5-app-dumper_v2.10.elf
   ```
   Pick the running title + destination drive → Start. Dump lands as a
   **per-title folder at the USB root** (dumper is USB-only).

**Folder map:**

| What | Where |
|---|---|
| Disc dump output | USB root, per-title folder (exFAT drive in the PS5) |
| `.fpkg` to install | **USB root** → etaHEN package installer |
| Folder-format PS5 dumps (internal) | `/data/etaHen/games/` |
| PS4 FPKG / PS5 DLC FPKG (internal) | `/data/etaHen/pkgs/` |
| USB mounts on console | `/mnt/...` (via websrv/ftpsrv/shsrv) |

## 5. Loading and running an .fpkg backup

- A PS5 game backup is a fake-signed package (PS5 magic `7F 46 49 48` = `\x7fFIH`;
  PS4 uses `7F 43 4E 54`). The **extension matters for the installer UI**: the
  native **Package Installer (etaHEN Toolbox → Package Installer) only lists
  `.pkg` files at the USB root** — a `.fpkg` file there shows "no packages".
  So for the native installer keep the name **`.pkg`** (kstuff patches the
  signature check, so fake-signed content installs). The `.fpkg` extension is
  what ItemzFlow / PS5 Xplorer / ShadowMount look for instead.
  Example: the two backups on the 2TB exFAT drive stay as
  `UP1018-PPSA01593_00-HOGWARTSLEGACY01-A0100-V0100.pkg` and
  `UP2470-PPSA02100_00-STRAYSIEA0000000-A0105-V0105.pkg` at the drive root.
- **Where**: `.pkg` at the **root of an exFAT USB stick** (the 2TB drive is
  already exFAT — PS5-readable as-is). Subfolders are NOT scanned by the native
  installer; to rename/move files on the USB while it's in the PS5, load
  `websrv-ps5.elf` and use http://10.11.12.74:8084 → `/mnt/usb0`.
- **How**: PS5 jailbroken with **kstuff + etaHEN loaded** → etaHEN Toolbox →
  **Package Installer** → the `.pkg` files at the USB root are listed → select →
  install. If the list is empty: (1) files must be `.pkg` (not `.fpkg`) at the USB
  **root**, (2) the USB must be mounted (check Settings → Storage, or websrv
  :8084 → `/mnt/usb0`), (3) kstuff must be loaded (autoloader does this).
  Fallback: enable **Direct Package Installer V2** in etaHEN Toolbox → Services,
  then install from a browser at `http://10.11.12.74:12800` (upload the .pkg).
  ItemzFlow's PKG installer works too (it lists `.fpkg`).
- **Run**: the game icon appears on the home screen → select and launch.
- Requirements: kstuff loaded, game requires FW ≤ 13.60, enough free space.
- fpkg backups are fake-signed → they install on **any** jailbroken PS5 (useful
  for a future PS5 Pro). Tethered: re-send kstuff+etaHEN after every full boot.
- **TROUBLESHOOTING — launch fails with `CE-100022-5` ("cannot be started")**: this
  is the 13.60 fpkg-launch failure (SCE_KERNEL_ERROR_EINVA). The old `kstuff.elf`
  / etaHEN-bundled kstuff-lite do NOT patch fpkg launch on 13.60. Fix: load
  **kstuff-ng v1.04** (`/app/tools/kstuff-ng-v1.04.elf`, EchoStretch/kstuff-ng,
  supports FW 1.00–13.60 incl. FPKG patch, sha256-verified):
  ```bash
  python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/kstuff-ng-v1.04.elf
  ```
  then launch the game again. If it still fails, the 13.60 fallback is
  folder-format dumps + ShadowMountPlus (`ShadowMountPlus_1.7beta11.elf`, games
  in `/data/etaHEN/games/` or USB `/etaHEN/games/`), not single-file fpkg installs.

## 6. File transfer / file manager

```bash
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/websrv-ps5.elf  # HTTP file manager :8084
python3 /app/tools/send_payload.py $PS5_HOST 9021 /app/tools/ftpsrv-ps5.elf  # FTP :2121 (full fs)
# shsrv shell: nc $PS5_HOST 2323  (or telnet)
```

## 7. Tools (all in `/app/tools/` inside the container — see `/app/TOOLS.md`)

`send_payload.py`, `shsrv-ps5.elf`, `kstuff.elf` v1.6.7, `etaHEN-2.5B.bin`,
`ps5-app-dumper_v2.10.elf`, `ftpsrv-ps5.elf`, `websrv-ps5.elf`,
`webkit-autoloader-installer_v0.8.4.elf`, `pldmgr_v0.6.3.elf` (Payload Manager, UI :8084),
`ps5debug-NG_v1.3.2.elf`, `CheatRunner_v0.18.1.elf`, `ps5-backpork.elf`, `klogsrv-ps5.elf`,
`elfldr-ps5-generic.elf`, `ps5-firmware-pin/`.
Not bundled: ItemzFlow `.pkg` (https://pkg-zone.com/details/ITEM00001), ps5upload app
(github.com/phantomptr/ps5upload), websrv emulator zips (CrispyDoom, DevilutionX,
EDuke32, FBNeo, FFplay, LakeSnes…), `replace_icon.elf`/`themes_ps.elf`.

**One-time QoL:** send `webkit-autoloader-installer_v0.8.4.elf` once → installs the
WebKit Autoloader pkg on the console → exploit auto-runs at boot; add kstuff+etaHEN
to `/data/ps5_autoloader/autoload.txt` to auto-load them. Then `pldmgr_v0.6.3.elf`
gives a browser Payload Manager on :8084.

## 8. Firmware update protection (pfSense)

- Domain override id 0: `update.playstation.net → 127.0.0.2` — blocks every
  `*.update.playstation.net` (PS3/PS4/PS5/Vita firmware servers). Verified blocked.
- Game/controller updates use other hosts (store/CDN) and still work — verified.
- The pin script additionally deletes any downloaded `/update/PS5UPDATE.PUP`.
- **To disable the block:** Services → DNS Resolver → Domain Overrides → delete id 0 → Apply.
- Rule of thumb: never confirm an update screen (✕ to dismiss); 14.x kills the exploit.
- FW 13.60 was installed offline via USB (verified PUP, MD5 06a74efce009503170b7add7fecfeb36);
  one-way, still jailbreakable.
- **Game updates vs firmware block (2026-12-15):** the PS5 game-update *check* queries
  `fXX01.ps5.update.playstation.net` (region eu → `feu01…`), which serves the XML
  with latest FW + PUP URL + per-game minimum firmware — under the blocked domain, so
  update checks fail with a DNS error. Game patch *downloads* come from
  `gst.prod.dl.playstation.net` / `sgst.prod.dl.playstation.net` (`dl.playstation.net`)
  and are never blocked. A temporary **host override id 7**
  (`feu01.ps5.update.playstation.net → 184.25.52.237`, host overrides beat the domain
  override in Unbound) was tried to let update checks through — but 2K27's latest
  patch requires FW > 13.60, so the console just prompted "update system software".
  **Decision: reverted (host override id 7 deleted 2026-12-15).** Update checks fail
  silently with a DNS error again; firmware PUP stays blocked (domain override id 0).
  To re-allow update checks temporarily: re-create host override
  `feu01.ps5.update.playstation.net → <akamai IP>` (resolve via
  `https://1.1.1.1/dns-query?name=feu01.ps5.update.playstation.net&type=A`), delete it
  again afterwards.
- **Game patch CDN also blocked (2026-12-15, after 2K27 incident):** host overrides →
  `127.0.0.2` for `gst.prod.dl.playstation.net`, `sgst.prod.dl.playstation.net`,
  `gs2.ww.prod.dl.playstation.net`, `gs-sec.ww.np.dl.playstation.net`,
  `gs2-sec.ww.prod.dl.playstation.net` (PS5/PS4 patch metadata + pkg). Controller
  firmware (`fwupdater.dl.playstation.net`) and RNPS feature updates still resolve.
  Verified: all five → 127.0.0.2, fwupdater resolves, manuals → 10.11.12.98.
- **13.60 game-launch method (folder dump + ShadowMountPlus, from the 13.60 megathread):**
  on 13.60, installed apps/fpkgs often fail to launch (CE-100022-5) or get stuck
  (2K27 → Learn2K only). The working method is a **folder dump on exFAT USB**:
  1. Dump the disc with `ps5-app-dumper` (web UI :8081) → per-title folder at USB root
  2. Move it to `/mnt/usbX/etaHEN/games/<TITLEID>/` (or `/data/etaHEN/games/` internal)
  3. Load `ShadowMountPlus_1.7beta11.elf`, mount the game with the **R/W button**
     (read-write permissions — 2K needs to write)
  4. Via FTP/file manager: mounted game at `/mnt/shadowmount/<TITLEID>/` → in the
     **`fakelib`** folder **delete `libScePlayGo.sprx`** (delete all of fakelib and
     add the latest `libSceAmpr.sprx` if present) — this fixes "stuck on Learn2K"
  5. Launch from the home screen. Offline modes only (Play Now/MyNBA/The W/Learn2K);
     everything else needs PSN.
  Optionally uninstall the disc-installed app first (PS5_Uninstaller) to avoid two tiles.
- **Exact working recipe for 2K27 on 13.60 (done 2026-12-15, internal /data, no USB needed):**
  1. Send `ps5-app-dumper_v2.10.elf` → web UI `http://10.11.12.74:8081`. Pairing: the
     6-digit code is on the TV; or read it via shsrv:
     `http2_get http://127.0.0.1:8081/api/whb/access?token=` (local = trusted, returns code),
     then `POST /api/whb/unlock {code}` → token.
  2. `POST /api/launch {title:"PPSA35889", force:1, token}` (suspends the running game),
     wait ~25 s for it to mount, then `POST /api/dump {app:"PPSA35889-app0", target:"/data", token}`.
     Dump lands at `/data/homebrew/ps5-app-dumper/dumps/PPSA35889-app0_NBA_2K27` (~300 GB
     decrypted; /data needs ~320 GB free).
  3. `mv` the dump folder to `/data/etaHEN/games/` (via shsrv).
  4. Send `ShadowMountPlus_1.7beta11.elf` → its API on `http://10.11.12.74:10101/api/v1`:
     `POST /games` (list), `POST /games/mount {title_id:"PPSA35889"}` (default mode; ro/rw
     modes 501 via API — R/W button is UI-only), and the Learn2K fix:
     `POST /games/fakelib {title_id:"PPSA35889", mode:"emulators"}` (applies next launch;
     = delete libScePlayGo.sprx from fakelib, keep AMPR emu).
  5. Resume the previous game via `POST /api/launch {title:"PPSA01325", force:1, token}`,
     then launch 2K27 from its home-screen tile.
- **Disc-bundled PUP warning:** game discs can carry `/mnt/disc/PS5/UPDATE/PS5UPDATE.PUP`
  (2K27 disc has a 2 GB one). NEVER install it — it's a newer FW and kills the jailbreak.
  The DNS block does not cover disc PUPs; the pin script only cleans `/update/`.
- **2K27 incident (2026-12-15):** while the update check was allowed, the console
  downloaded the latest 2K27 pkg from `gst.prod.dl.playstation.net` (119 GB, full
  re-download) — that version requires FW > 13.60, so the game then forced a system
  upgrade and would not start. **Fix:** Settings → Storage → Games → delete NBA 2K27,
  re-insert the disc → base version installs from disc (runs on 13.60). With the patch
  hosts now blocked, it won't re-download. Never confirm update prompts (✕).
- **Safety of game-only updates:** the patch itself is fine to install with kstuff
  loaded, BUT (a) check the patch's required FW first — if it needs > 13.60 the game
  won't launch while jailbroken (the feu01 XML lists per-game minimum FW); (b) any
  PSN contact from a jailbroken console carries account/CID ban risk — never sign
  into PSN on this console; CDN patch downloads without sign-in are the accepted
  low-risk path. 2K27 roster/online updates need PSN → unavailable offline anyway.

## 9. AdGuard Home note

Keep the PS5 on **pfSense DNS** (plain DHCP — its reservation has no custom DNS).
AdGuard's upstream is pfSense, so the update block holds for AdGuard clients too,
but AdGuard's parental filter blocks the `playstation` service → via AdGuard
`manuals.playstation.net` → 0.0.0.0 and the exploit page would NOT load. Do not add
the PS5 to the AdGuard list; if ever needed, use per-client allow rules:
`@@||playstation.net^$client=10.11.12.74` / `@@||playstation.com^$client=10.11.12.74`.
Never repoint AdGuard's upstream away from 10.11.12.254.

## 10. PS5 Pro / factory reset / moving backups

- A PS5 Pro must **already be on FW ≤ 13.60** (14.x = no public exploit, no general
  downgrade). Check Settings → System → System Software first; never update it.
- New console → new IP → update the DHCP reservation and `PS5_HOST`.
- Move `.fpkg` files via USB (exFAT root) or FTP; install on the target console with
  etaHEN. Save data: Settings → Saved Data → Copy to USB (works without jailbreak),
  or etaHEN/ItemzFlow save backup.
- Factory reset wipes `/data` (keep dumps on USB); firmware unchanged → still
  jailbreakable; re-run §0. The hassio side needs no changes.

## 11. Optional / left to do

- Install WebKit Autoloader + Payload Manager (§7) to remove manual per-boot steps.
- Install ItemzFlow, ps5debug-NG, CheatRunner, BackPork, emulators, themes.
- `--full` pin (edits console `/etc/hosts`) — needs kstuff/etaHEN loaded first.

## 12. Rollback / giving up (DONE 2026-12-15 — user chose to upgrade FW to 14.x)

**WARNING: FW 14.x has no public exploit and no downgrade — the jailbreak is permanently
lost on this console. Folder dumps (Stray, 2K27) and fake-signed installs stop launching.**

What was reverted on 2026-12-15:
- pfSense DNS Resolver: deleted Domain Override `update.playstation.net → 127.0.0.2` and
  ALL game-patch host overrides (`gst`/`sgst.prod.dl`, `gs2`/`gs2-sec.ww.prod.dl`,
  `gs-sec.ww.np.dl` → 127.0.0.2). The `manuals.playstation.net → 10.11.12.98` exploit
  host override was also removed. Verified: all playstation.net hosts resolve to real IPs.
  No firewall rules ever blocked the PS5 (default allow LAN→any) — nothing to revert there.
- Console: `ps5-fw-unpin.py --host 10.11.12.74` run (no --full pin had been applied).
  Re-enable **Settings → System → System Software and Updates → Automatic Downloads → On**.
- Then upgrade: Settings → System → System Software Update → Update Now (fetches 14.10),
  or install a PUP from USB. The 2K27 disc's bundled `/mnt/disc/PS5/UPDATE/PS5UPDATE.PUP`
  is now safe to use too.
- **CE-100030-4 during the 14.10 update (2026-12-15):** happens when the update runs
  while the console is still jailbroken (kstuff patches active → PUP verification fails;
  `/update/` was empty, no stale file). Fix: **full power off/on, do NOT run the exploit**
  (the manuals override is gone, so the User's Guide no longer loads the exploit anyway),
  then retry Settings → System → System Software Update. Fallback: USB PUP at
  `PS5/UPDATE/PS5UPDATE.PUP` on an exFAT drive.
- Left in place (harmless, no longer blocking anything): the hassio add-on
  `e6c4340c_ps5_relapse_host` + nginx server block `ps5-relapse.conf` (uninstall via
  `ha store apps uninstall` + delete the conf + restart nginx if desired); HA sensors/
  automations for ports 9021/2323 (will just read offline — disable them in
  PS5-HA-SNIPPETS.yaml); the exploit site files in this repo.
- Cleanup on the console after upgrade (won't run without jailbreak, free the space):
  `/data/etaHEN/games/PPSA35889-app0_NBA_2K27` (~300 GB), `/data/homebrew/ps5-app-dumper/`,
  `/data/homebrew/PPSA99180`, `/data/homebrew/PPSA99986`, `/data/shadowmount/`, and the
  fake-signed installs in `/user/app/` (Stray PPSA02100 — delete via Settings → Storage).
  The disc-installed NBA 2K27 base version keeps working on 14.x normally.
- To re-create the exploit setup on a FUTURE console (must be FW ≤ 13.60): re-add pfSense
  Host Override `manuals.playstation.net → <hassio IP>`, re-add Domain Override
  `update.playstation.net → 127.0.0.2`, install this add-on from
  `github.com/override80/ps5-relapse-host-addon`, add the nginx server block, and follow §0.
- **Disable debug menus ("debugs off")**: edit `/data/etaHEN/config-1360-port.ini`
  (via FTP :2121) → `PS5Debug=0` (hides Debug Settings) and `toolbox_auto_start=0`
  (toolbox doesn't auto-open); both take effect on next etaHEN start. If the
  Debug Settings entry is still visible in the current session (ps5debug-NG loaded),
  one reboot clears it — payloads don't survive a reboot.
- hassio: remove `/usr/share/hassio/share/nginx/nginx_proxy/ps5-relapse.conf` and
  `/usr/share/hassio/ssl/manuals_*.pem`, restart nginx add-on, uninstall the add-on.
- PS5: `python3 pin/ps5-fw-unpin.py --host 10.11.12.74` (while jailbroken).

## 13. Game firmware requirements & in-game updates (e.g. NBA 2K26/2K27)

- Newer games/updates increasingly require FW **14.00+** (e.g. Wolverine patch
  1.001.005 → 13.60 disc / 14.00 digital). On this console, a disc needing higher
  FW triggers a system-update prompt that our DNS block prevents → **such games are
  unplayable while the console stays jailbroken**.
- Check a game before buying: insert the disc and see if it prompts an update, or
  dump it and read `SystemVer` in `param.sfo`.
- Rule of thumb (GBAtemp): games/updates released on or before 2023-09-13 are
  guaranteed ≤ 7.61; 2023-09-13 → 2023-10-26 may need 8.00+. Later releases climb
  toward 13.60/14.00.
- **Spider-Man (PS5 disc)**: SM1 Remastered / Miles Morales (2020–21) need ~4–6.x;
  Spider-Man 2 (Oct 2023) base disc ~7–8.x → all run on 13.60 from disc. Patches
  are PSN-only (unavailable offline), so you play the disc's base patch level.
- **Uncharted: Legacy of Thieves Collection (PS5 disc, Jan 2022)** — the "4+5"
  package is Uncharted 4 + The Lost Legacy: base ~6.x, PS5 patch 1.5.x ~7.x → runs
  fine. Caveat: the cheap $10 PS4-disc *upgrade* needs the PS4 disc inserted to
  verify; the standalone PS5 disc is self-contained.
- **NBA 2K26**: base disc likely ran on 13.40; offline modes (Play Now, MyNBA,
  The W, MyLEAGUE) work without internet; online modes need PSN.
- **NBA 2K27** (released 2026-09-04, built against the 13.60-era SDK): disc
  `SystemVer` likely 13.60 → runs on this console now (after the 13.60 upgrade);
  verify by inserting the disc / reading `param.sfo`. Even then: online modes need
  PSN (14.10) → offline only, and 2K games often require online validation for
  many modes. Roster updates are delivered via 2K's in-game service (needs PSN) →
  **not available offline**; scene patch tools only cover PSN patch PKGs ≤ your FW,
  not 2K rosters.
- **Playability verdict (2026-12-15, community-verified):** 2K27 (PPSA35889) IS playable
  on jailbroken 13.60 — but ONLY as a folder dump (ShadowMountPlus R/W + delete
  `libScePlayGo.sprx` from `fakelib`, see §5), and ONLY offline modes: Play Now,
  Learn 2K, MyNBA/MyGM, The W. Online modes, rosters and patches need PSN →
  unavailable (ban risk). The disc-installed app gets stuck at Learn2K; the dump
  with the fakelib fix does not. Latest PSN patch (needs FW > 13.60) can't be
  installed → you play an older patch level, fine for offline modes.
- **2026-12-15 confirmed:** 2K27's latest patch requires FW > 13.60 — after allowing
  the update-check XML (host override id 7, `feu01.ps5.update.playstation.net`), the
  console prompts **"update system software"** when checking for the 2K27 update.
  **Never confirm (✕ to dismiss).** The PUP download is DNS-blocked (domain override
  id 0, `dXX01…` SERVFAIL) so it can't install anyway — but if it ever succeeded,
  the next reboot would force-install 14.x and the jailbreak would be gone.
  Consequence: on 13.60 you can only play 2K27 at its **base disc version**, no patch.
  Same rule for any game whose latest patch needs newer FW.

## 14. Safety notes

Dump/load only games you own. Stay offline. The jailbreak is tethered and can crash
the console — expect occasional hard resets (press power twice after a panic).
Never install a firmware update.

## 15. Monitoring & managing the PS5 from Home Assistant (LAN-only)

Snippets: `PS5-HA-SNIPPETS.yaml` (see repo root / Desktop).

- **Presence**: UniFi integration `device_tracker` for MAC `b4:1f:4d:f2:84:f8`, or a
  `ping` binary sensor (PS5 answers ICMP only when fully on).
- **State sensors**: `command_line` binary sensors probing ports — 9021 (jailbroken),
  2323 (shsrv), 2121 (ftp), 8084 (websrv).
- **Auto-payload automation**: when 9021 flips on, HA can send shsrv/kstuff/etaHEN
  via `nc` automatically — but if the console's **WebKit Autoloader** pkg is
  installed (autoload.txt: shsrv, kstuff, etaHEN), keep that HA automation
  **disabled** (`enabled: false` in the snippets) to avoid double-loading payloads.
- **Auto-pin**: when the 2323 (shsrv) sensor flips on, HA runs `ps5-fw-pin.py`
  automatically (copy `tools/ps5-firmware-pin` to `/config/ps5-tools/` first).
- **Existing integrations to reuse instead of writing our own**:
  - `Phynix88/ps5-hass` (+ `ps5-hass-payload`, HACS/Marketplace) — LAN integration with
    a media_player and **payload switches** (start/stop ftpsrv etc. from HA).
  - `Marice/ps5-homeassistant` — on-console payload publishing temps/power/FPS/current
    game over **MQTT with HA discovery** (needs the Mosquitto broker addon) → a "PS5"
    device appears by itself. Best monitoring option.
  - The `ps5-mqtt` family (FunkeyFlo, SaurabhK0001, …) and `ha-ps5`/`ha-playstation`
    talk to **PSN** — not usable for a LAN-only console.
- **Custom integration vs snippets**: not worth building your own yet — ps5-hass +
  MQTT discovery + these snippets cover it. Revisit only if you need custom entities
  beyond that; then scaffold a private repo under github.com/override80.
- **Wake-on-LAN**: works only over **wired Ethernet** (magic packet needs the link
  pulse; WiFi NICs don't listen in low-power). Your PS5 is on WiFi → WoL won't work
  reliably; plug it into a switch if you want HA `wake_on_lan`. On the PS5 enable:
  Settings → System → Power Saving → Rest Mode → "Stay Connected to the Internet"
  + "Enable Turning On PS5 from Network".
- **Wired vs WiFi**: protections (DNS update block, PSN FW gate, exploit redirect) are
  connection-type independent — wired only adds WoL + faster LAN transfers.
