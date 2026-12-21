# LogLab M09 - Deployment Notes


## Deployment VM B Monitor + Nginx — Arhasya

Role: Monitor (VM B). Cabang: `feat/m09-arhasya-monitor-deploy`. Commit yang dideploy: `d89e04264635f93e57fc2ba7f901bb386533d69e` (cabang `dev`, tanpa perubahan kode Monitor).

### 1. Lingkungan VM B

| Item | Nilai |
| --- | --- |
| Hostname | `loglab-monitor` |
| OS / kernel | Debian GNU/Linux 13 (trixie), Linux 6.12.113+deb13-amd64 |
| Platform | VMware Virtual Platform |
| RAM / swap | 1,9 GiB / 1,1 GiB |
| Disk root | 19 GB, terpakai 33% (5,8 GB) |
| Python | 3.13.5 |
| IP VM B / IP host | 172.16.202.22 / 172.16.202.1 |
| Profil / kontrak | `dev-remote` / 1.1.0 |
| Model | `lr-baseline-1.0.0`, sha256 `f629e10053119f6b4cf780195c204956e973cdd28755dc4efc5506e4a861e040` |
| Layanan | `loglab-monitor` dan `loglab-monitor-backup.timer`: `enabled` dan `active` |

### 2. Langkah yang dijalankan

1. Backup state lama (`ca.crt`, `monitor.env`, `monitor.sqlite3`, `tls.crt`, `tls.key`) ke `/root/loglab-old-1.0.0/`, lalu bersihkan `/etc/loglab` dan `/var/lib/loglab` karena env lama (kontrak 1.0.0) ditolak kode baru.
2. Buat cabang `feat/m09-arhasya-monitor-deploy` dari `dev`.
3. Buat bundle kredensial (rahasia, tidak di Git) dengan `IP_HOST_B=172.16.202.1`, `IP_VM_B=172.16.202.22`, SAN `IP:172.16.202.1,IP:172.16.202.22,DNS:loglab-monitor.internal`, profil `dev-remote`.
4. `make setup-monitor LOGLAB_BUNDLE=$HOME/loglab-bundle-arhasya LOGLAB_SKIP_FIREWALL=1`. Hasil: `PASS: monitor env matches contract 1.1.0 (profile=dev-remote)`, model baseline terpasang, `==> SIAP`. Firewall dilewati sementara (dikerjakan di M12).
5. Health: `{"service":"loglab-monitor","state":"ready","contract_version":"1.1.0"}`.
6. Akses dari klien luar VM (Windows host) lewat `https://172.16.202.1:8443` memakai CA lab, tanpa peringatan sertifikat.
7. Replay `peer_sim source --scenario all`, lalu SC-08 dijalankan ulang.

### 3. Hasil replay dan bukti dashboard

Replay penuh: `EXIT=0`, `committed_sequence: 48`, `clock_offset_ms: 4`, SC-01 sampai SC-08 berstatus `ok` (event terkirim 2, 3, 9, 12, 12, 8, 2, 1). Replay SC-08 tambahan (dijalankan dua kali): `committed_sequence: 50`, `clock_offset_ms: 46`.

| Skenario | Window (UTC) | Hasil di Monitor |
| --- | --- | --- |
| SC-04 brute-force | 08:16 | `failure_count=12`; Rules `suspicious` (`REPEATED_FAILURES`); ML `suspicious` 0.9891 |
| SC-05 akun menyapu | 08:17 | Rules `suspicious` (`REPEATED_FAILURES`, `ACCOUNT_SWEEP`); ML `suspicious` 0.9890 |
| SC-06 gray area | 08:18 | `failure_count=8`; Rules `normal`; ML `suspicious` 0.9164 |
| SC-01 normal | 08:13 | Rules `normal`; ML `normal` 0.0008 |
| SC-08 tidak layak | 16:06 | `STALE (heartbeat_stale)`; Rules dan ML `ineligible`; tidak ada label `normal` |

Bukti (di luar Git): `m09-01-dashboard.png`, `m09-02-sc04.png`, `m09-03-sc06.png`, `m09-04-sc08-open.png`, `m09-05-snapshot-list.png`, `m09-06-normal-ready.png`, `m09-07-stale-not-normal.png`, `m09-08-snapshot-list-ready.png`. Log: `~/loglab-evidence/m09-arhasya-deploy.log`, `m09-arhasya-replay.log`, `m09-arhasya-replay-sc08.log`, `m09-arhasya-nginx-syntax.log`.

### 4. Setup idempotent dan reboot

Setup dijalankan ulang: berkas `ca.crt`, `monitor.env`, `tls.crt`, `tls.key`, dan `model.json` dilaporkan "Sudah ada, tidak ditimpa", validasi kontrak 1.1.0 lolos, layanan tetap `active`. Setelah `sudo reboot`, pada 16:09:44 WIB (`uptime`: up 0 minutes) layanan dan timer `active` dan `/health` menjawab `ready` (kontrak 1.1.0), yaitu pulih dalam 60 detik.

### 5. Rollback (sementara ke `d89e042`; tag `baseline-v1` belum ada)

Tag `baseline-v1` belum dibuat (menurut Juan, menunggu PR M08 Erna masuk). Atas arahan Juan, uji rollback sementara memakai `git switch --detach d89e042` (kode identik dengan baseline M08 di `dev`). Hasil 2026-12-13: (1) pindah ke `d89e042`, `systemctl restart loglab-monitor`, status `active`, `/health` `ready` kontrak 1.1.0 (10:52:01 WIB); (2) kembali ke `feat/m09-arhasya-monitor-deploy`, restart, status `active`, `/health` `ready` kontrak 1.1.0 (10:52:20 WIB). Karena target kodenya identik, uji ini membuktikan mekanisme rollback (pindah kode, restart, health, kembali). Akan diulang ke tag `baseline-v1` setelah tag dibuat. Log: `m09-arhasya-deploy.log`.

### 6. Deviasi dan temuan

- **Nginx di host Windows tidak bisa dijalankan**: `nginx.exe` (unsigned) diblokir Smart App Control. Smart App Control tidak dinonaktifkan. Sebagai pengganti fungsional dipakai `netsh interface portproxy` `172.16.202.1:8443 -> 172.16.202.22:8443` (L4; TLS tetap end-to-end ke Monitor) dengan aturan firewall Windows inbound TCP 8443 dari 172.16.202.0/24. Nginx asli dari Debian (1.26.3-3+deb13u12, dengan modul `stream`, `stream_ssl_module`, `stream_ssl_preread_module`) hanya dipakai untuk bukti `nginx -V` dan uji sintaks, lalu dihapus.
- Klien Windows memakai `curl.exe --ssl-no-revoke` karena pemeriksaan revokasi schannel gagal untuk CA lab.
- NTP sempat `synchronized: no` (offset +17 ms), dipulihkan dengan `timedatectl set-ntp true` dan restart `systemd-timesyncd`.
- Temuan untuk M12: listener `apache2` (port 80), `cupsd` (127.0.0.1/::1:631), dan `avahi-daemon` (UDP) aktif, dan akan dimatikan saat hardening.

### Deviasi Lingkungan (Smart App Control)

**Penyebab.** Host Windows laptop Arhasya memakai Smart App Control (`VerifiedAndReputablePolicyState` bernilai 1, aktif). `nginx.exe` dari paket resmi tidak bertanda tangan digital sehingga diblokir. Smart App Control tidak dinonaktifkan.

**Pengganti.** `netsh interface portproxy v4tov4` sebagai L4 TCP forwarder di host (fungsi sama dengan Nginx `stream`). TLS, verifikasi CA, token Bearer, dan header keamanan tetap end-to-end di Uvicorn VM B; forwarder tidak mengakhiri TLS. Diterima Juan pada 2026-12-14 sebagai deviasi lingkungan untuk mode `dev-remote`; `staging` dan `production` tetap `vmware-host-only`.

**Perintah yang dipasang (Windows PowerShell sebagai Administrator).**

    netsh interface portproxy add v4tov4 listenaddress=172.16.202.1 listenport=8443 connectaddress=172.16.202.22 connectport=8443
    netsh advfirewall firewall add rule name="LogLab 8443 VMnet1" dir=in action=allow protocol=TCP localip=172.16.202.1 localport=8443 remoteip=172.16.202.0/24

**Keadaan terpasang (hasil `show`, 2026-12-14).**

    netsh interface portproxy show v4tov4
      172.16.202.1    8443    172.16.202.22    8443

    netsh advfirewall firewall show rule name="LogLab 8443 VMnet1"
      Enabled: Yes   Direction: In   Action: Allow   Protocol: TCP   LocalPort: 8443
      LocalIP: 172.16.202.1/32   RemoteIP: 172.16.202.0/24   Profiles: Domain,Private,Public

Aturan firewall dibatasi ke subnet host-only `172.16.202.0/24` dan alamat host `172.16.202.1`; tidak dibuka bebas.

**Rollback (menghapus deviasi).**

    netsh interface portproxy delete v4tov4 listenaddress=172.16.202.1 listenport=8443
    netsh advfirewall firewall delete rule name="LogLab 8443 VMnet1"

**Bukti Nginx pengganti.** Nginx dari Debian (1.26.3-3+deb13u12, modul `stream`, `stream_ssl_module`, `stream_ssl_preread_module`) dipakai hanya untuk bukti `nginx -V` dan uji sintaks, lalu dihapus (`m09-arhasya-nginx-syntax.log`).

**Catatan M12 (K-M8).** Forwarder host memakai L4 `netsh portproxy`. Jaminan HTTP (CSP, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`) dan batas payload tetap diberikan Uvicorn VM B (K-M7).

---

## Deployment VM A Source — Erna

Role: Source (VM A). Cabang: `feat/m09-erna-deployment`. Commit dasar yang dideploy: `52c0a9f` (cabang `dev`, kontrak `1.1.0`).

### 1. Lingkungan VM A

| Item | Nilai |
| --- | --- |
| Hostname | `loglab-source` |
| OS / kernel | Debian GNU/Linux 13 (trixie) |
| RAM | 1 GiB (1 vCPU) |
| Python | 3.13 (`.venv`) |
| IP VM A | `172.16.202.21` (host-only), `192.168.56.102` (host-only alt), `10.0.3.15` (NAT) |
| Target Monitor (`dev-remote`) | `https://172.16.202.1:8443` |
| Profil / kontrak | `dev-remote` / `1.1.0` |
| Layanan | `loglab-source.service`: `enabled` dan `active` |

### 2. Langkah yang dijalankan

1. Backup state kontrak lama (`1.0.0`) dari `/etc/loglab` dan `/var/lib/loglab` ke `/root/loglab-old-1.0.0/`, lalu bersihkan kedua direktori tersebut.
2. Buat cabang `feat/m09-erna-deployment` dari `dev` terbaru (`52c0a9f`).
3. Buat bundle kredensial di luar repo (`~/loglab-bundle-erna`) memakai `scripts/make_lab_bundle.py --profile dev-remote --source-bind 172.16.202.21 --monitor-url https://172.16.202.1:8443 --source-san IP:172.16.202.21,IP:192.168.56.102,DNS:loglab-source.internal`.
4. Jalankan `sudo LOGLAB_BUNDLE=$HOME/loglab-bundle-erna LOGLAB_SKIP_FIREWALL=1 bash deployment/source/setup.sh`. Hasil: `PASS: source env matches contract 1.1.0 (profile=dev-remote)`, sertifikat TLS terverifikasi, 2 akun fiktif ditambahkan, unit `loglab-source.service` aktif, dan `/health` menjawab HTTPS. Firewall dilewati sementara (dikerjakan di M12).

### 3. Setup idempotent dan rollback

- **Setup idempotent:** `setup.sh` dijalankan ulang; berkas `ca.crt`, `source.env`, `tls.crt`, `tls.key`, dan `test-accounts.json` dilaporkan `Sudah ada, tidak ditimpa`, akun baru `0 dari 2`, validasi kontrak `1.1.0` lolos, dan `/health` tetap menjawab `ready`.
- **Uji rollback:** `git switch --detach 52c0a9f` diikuti `sudo systemctl restart loglab-source.service` -> status `active` dan `/health` menjawab `ready`; kembali ke `feat/m09-erna-deployment` dan restart -> status `active` dan `/health` tetap `ready`.
- **Bukti log (di luar Git):** `~/loglab-evidence/m09-erna-deploy.log` dan `~/loglab-evidence/m09-erna-verify.log`.
