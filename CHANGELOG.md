# Changelog

## 1.0.0
- Initial: Relapse-Exploit site (7.00-13.60 offsets + payloads) served on host
  port 8082/8444 via serve_tls.py (no-store headers, deep-path mapping for the
  User's Guide URL). Bundled tools: send_payload.py, shsrv-ps5.elf,
  elfldr-ps5-generic.elf, ps5-firmware-pin.

## 1.1.0
- Tools usable inside the container via docker exec: TOOLS.md added to the image
  (/app/TOOLS.md), netcat-openbsd installed, send_payload.py now defaults to
  PS5_HOST/PS5_PORT/PS5_PAYLOAD env vars (PS5_HOST defaults to 10.11.12.74).

## 1.1.1
- Docs: name-agnostic docker exec command (container is app_<repo>_ps5_relapse_host).

## 1.2.0
- Added disc backup/load payloads to /app/tools: kstuff.elf v1.6.7, etaHEN-2.5B.bin,
  ps5-app-dumper_v2.10.elf; TOOLS.md gained a "Backup & load your own disc games" section.

## 1.3.0
- Added ftpsrv-ps5.elf (FTP :2121) and websrv-ps5.elf (HTTP :8084) to /app/tools.
- TOOLS.md: file transfer, moving backups / PS5 Pro / factory reset, other tools.

## 1.4.0
- Bundled all tools in /app/tools: webkit-autoloader-installer v0.8.4, pldmgr v0.6.3,
  ps5debug-NG v1.3.2, CheatRunner v0.18.1, ps5-backpork, klogsrv-ps5.
- TOOLS.md rewritten: per-tool instructions, exact backup folders (USB root for
  dumps/installs, /data/etaHen/games, /data/etaHen/pkgs), autoloader setup, pfSense
  update-block location.

## 1.5.0
- Added GUIDE.md (comprehensive day-to-day guide) to the image at /app/GUIDE.md.

## 1.5.1
- GUIDE.md: AdGuard Home note — PS5 stays on pfSense DNS (parental filter blocks the
  playstation service via AdGuard; per-client allow rules documented as fallback).

## 1.5.2
- TOOLS.md: "Installing and running an .fpkg" section (USB root, etaHEN installer,
  /data/etaHen/games for folder dumps, kstuff requirement, FW limit).

## 1.5.3
- GUIDE.md: QUICK START section 0 (next-boot full-chain checklist) at the top.

## 1.5.4
- TOOLS.md: "How sending a payload works" + exact CLI commands (nc probes, send_payload.py,
  nc one-liner, shell usage, pin).

## 1.5.5
- Exploit page now mirrors every log line to the host (POST /__log); fetch the full log
  via GET /__log (add ?clear=1 to reset). serve_tls.py implements the endpoint.

## 1.5.6
- MANUAL.md (full day-to-day manual) added to the repo and the image at /app/MANUAL.md.

## 1.6.1
- Fixed "Jailbreak button does nothing": the fork's index.html links to run.html,
  which was missing from our copy, so serve_tls.py's index.html fallback re-served
  the menu page. Added run.html from upstream (verified offsets/, payloads/, src/
  are complete vs manos555555/Relapse-Exploit).

## 1.6.0
- Swapped the served exploit site to the manos555555/Relapse-Exploit fork (pre-flight
  offset checks, payload menu, 5/5 stable on 13.60). Kept our serve_tls.py (path
  mapping + /__log capture, beacon re-applied to the fork site.js).
- Merged the fork payloads into /app/tools (etaHEN-13.60.elf, kstuff-lite, ShadowMountPlus,
  WebKit-Autoloader-Installer v0.6.2, PKG-Manager, onionHEN, garlic-savemgr, zftpd, ...).
