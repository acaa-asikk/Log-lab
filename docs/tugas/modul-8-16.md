# Pembagian Tugas Tim: Modul 8 s.d. Modul 16 (Spesifik per VM)

Dokumen ini memecah seluruh pekerjaan **Modul 8 sampai Modul 16** (sesuai buku kerja *Modul Praktikum Rekayasa Sistem*) ke **2 anggota tim berdasarkan VM masing-masing** tanpa ada ruang asumsi:

- **Erna** — Pemilik **VM A (`LogLab-Source-Erna`) / Service `Source`**
- **Arhasya** — Pemilik **VM B (`LogLab-Monitor-Arhasya`) / Service `Monitor` + ML Runtime + Nginx**
- **Integrator (`sedam-or`)** — Penjaga kontrak, review PR, pembekuan tag (`baseline-v1`, `final-candidate`), serta penggabungan lembar artefak tim (`LogLab_M08..M16`).

> **Aturan Kerja Mandiri Tanpa Saling Menunggu:**  
> Erna dan Arhasya masing-masing cukup menyalakan **1 VM di laptop sendiri** dan mengaksesnya via SSH. Erna menguji VM A secara nyata terhadap `peer_sim monitor`, sedangkan Arhasya menguji VM B terhadap `peer_sim source` dan `models/baseline-v1/model.json`. Keduanya baru digabungkan pada titik integrasi lintas VM (Modul 9/15).

![Peta Pembagian Tugas Modul 8 sampai Modul 16](../architecture/assets/learning/modul-8-16-roadmap.png)

[Sumber Mermaid](../architecture/assets/learning/modul-8-16-roadmap.mmd).

---

## Ringkasan Artefak Modul 8–16

| Modul | Topik | Nama Artefak Tim | Format | Penanggung Jawab Utama |
| --- | --- | --- | --- | --- |
| **M08** | Engineering Baseline Review | `LogLab_M08_Baseline-Review.pdf` | Markdown + PDF + tag `baseline-v1` | Bersama (Audit per VM) |
| **M09** | System Deployment | `LogLab_M09_Deployment-Notes.pdf` | File config native + Markdown + PDF | Erna (VM A) + Arhasya (VM B + Nginx) |
| **M10** | Monitoring, Logging & Health Check | `LogLab_M10_Monitoring-Evidence.xlsx` | XLSX (4 sheet) + raw log | Erna (Source) + Arhasya (Monitor + ML) |
| **M11** | Automation Lokal | `LogLab_M11_Automation-Workflow.pdf` | Script pipeline + Markdown + PDF | Erna (`pipeline_source.sh`) + Arhasya (`pipeline_monitor.sh`) |
| **M12** | System Security & Hardening | `LogLab_M12_Hardening-Checklist.xlsx` | XLSX (3 sheet) + config `.nft`/Nginx | Erna (Hardening VM A) + Arhasya (Hardening VM B + Nginx) |
| **M13** | Failure Simulation & Recovery | `LogLab_M13_Recovery-Report.pdf` | Script/unit backup + Markdown + PDF | Erna (Outage 60s & Source Backup) + Arhasya (Model Fail & Monitor Restore) |
| **M14** | SLI, SLO & Reliability | `LogLab_M14_Reliability-Evidence.xlsx` | XLSX (4 sheet) + CSV pengukuran | Erna (SLI Source) + Arhasya (SLI Monitor + Load Test) |
| **M15** | Integrated Engineering System | `LogLab_M15_Final-Engineering-System` | Tag `final-candidate` + Final Tech Doc PDF | Bersama (Promosi `staging` -> `production`) |
| **M16** | Demonstration & Technical Defense | `LogLab_M16_Final-Submission` | Folder final + `README-FINAL.pdf` | Defense Individu sesuai VM |

---

## Modul 8 — Engineering Baseline Review (Baseline v1 / UTS)

**Tujuan:** Membekukan baseline tanpa menambah fitur baru, membuktikan clone bersih di VM bisa dibangun ulang, serta mencatat temuan backlog perbaikan untuk Modul 9–14.

### Tugas Spesifik Erna (VM A — Source)
- **Branch kerja:** `docs/m08-erna-baseline-review`
- **File yang diubah:**
  - `docs/tugas/erna.md` (bagian `## Catatan hasil` — isi hasil uji aktual di VM A tanpa dummy).
  - `docs/artefak/LogLab_M08_Baseline-Review.md` (bagian **Source / VM A**: status traceability `EP-01`..`EP-07` dan temuan backlog Source).
- **Yang harus dikerjakan via SSH di VM A:**
  1. Clone bersih ke folder uji sementara `git clone --branch dev https://github.com/sedam-or/Log-lab.git /tmp/LogLab-m08-check`.
  2. Jalankan `make dev-setup`, `make check-contract`, `make first-check ROLE=source`, dan `make test`.
  3. Dokumentasikan rantai traceability: `POST /api/v1/login` (`src/loglab/source_app.py`) -> `SourceService.login()` (`src/loglab/source_service.py`) -> `Sender.run_once()` (`src/loglab/sender.py`) -> `tests/test_source.py` + `tests/test_sender.py`.
  4. Catat temuan nyata ke daftar backlog UTS (khususnya: `deployment/source/` belum memiliki unit timer backup dan `restore_drill.py` seperti Monitor).
- **Evidence yang disetor:** Log terminal clone bersih + output `make test` (simpan privat di `~/loglab-evidence/m08-erna.log`) dan tabel ringkasan aman di PR.

### Tugas Spesifik Arhasya (VM B — Monitor)
- **Branch kerja:** `docs/m08-arhasya-baseline-review`
- **File yang diubah:**
  - `docs/tugas/arhasya.md` (bagian `## Catatan hasil` — perbarui status `model.json` dan baseline container/VM).
  - `docs/artefak/LogLab_M08_Baseline-Review.md` (bagian **Monitor / VM B**: status traceability `AA-01`..`AA-05`, `ML-01`..`ML-06`, `UI-01`..`UI-05` dan temuan backlog Monitor).
- **Yang harus dikerjakan via SSH di VM B:**
  1. Clone bersih ke `/tmp/LogLab-m08-check`, jalankan `make dev-setup`, `make check-contract`, `make first-check ROLE=monitor`, `make test` (termasuk `tests/test_ml_pipeline.py`).
  2. Dokumentasikan rantai traceability: `POST /api/v1/events` (`src/loglab/monitor_app.py`) -> `seal_due_snapshots()` / `apply_rules()` (`src/loglab/analysis.py`) -> `load_model()` / `predict()` (`src/loglab/model.py`) -> `console.py` + `models/baseline-v1/model.json`.
  3. Catat temuan backlog UTS: verifikasi Nginx `dev-remote`, pemakaian `model.json` nyata di `/var/lib/loglab/`, dan pengujian `peer_sim source`.
- **Evidence yang disetor:** Log terminal clone bersih + output `make test` + bukti hash `models/baseline-v1/model.json.sha256`.

### Titik Gabung Integrator (M08)
- Integrator membekukan commit hasil review: `git tag -a baseline-v1 -m "UTS baseline v1" && git push origin baseline-v1`, lalu mengekspor `docs/artefak/LogLab_M08_Baseline-Review.pdf`.

---

## Modul 9 — System Deployment (Running Service + Nginx)

**Tujuan:** Menjalankan kedua service sebagai daemon `systemd` di VM masing-masing, memverifikasi akses HTTPS dari client lain (termasuk lewat Nginx untuk `dev-remote`), dan menguji prosedur rollback.

### Tugas Spesifik Erna (VM A — Source)
- **Branch kerja:** `feat/m09-erna-source-deploy`
- **File yang diubah / dilengkapi:**
  - `docs/artefak/LogLab_M09_Deployment-Notes.md` (bagian **Deployment VM A Source**: alamat aktual sesi, langkah setup, hasil verifikasi `peer_sim monitor`, prosedur rollback).
  - `deployment/source/setup.sh` *(hanya jika ditemukan bug spesifik pada Debian 13 VM A saat dijalankan)*.
- **Yang harus dikerjakan via SSH di VM A:**
  1. Siapkan bundle `dev-remote` (atau pakai bundle pasangan dari Integrator), salin `source/` + `ca.crt` ke `~/bundle/` di VM A.
  2. Jalankan `make dev-setup` lalu `sudo make setup-source LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1`.
  3. Pastikan `systemctl status loglab-source` aktif dan `curl --cacert /etc/loglab/ca.crt https://<IP_VM_A>:8443/health` mengembalikan `{"state":"ready"}`.
  4. **Uji mandiri tanpa VM B:** Jalankan `peer_sim monitor` di host laptop Erna (port `9443`), arahkan `LOGLAB_MONITOR_URL` di `/etc/loglab/source.env` ke host Erna, login via `https://<IP_VM_A>:8443/login` dengan `demo-user-01`, dan pastikan `/_sim/summary` mencatat `stored_count >= 1`.
  5. **Uji rollback:** Checkout tag/commit sebelumnya di clone uji atau kembalikan versi service, jalankan `sudo systemctl restart loglab-source`, verifikasi `/health` tetap `ready`, lalu kembali ke commit target.
- **Evidence yang disetor:** Screenshot VMware VM A + output SSH `hostname`, `ip -br addr`, `systemctl is-active loglab-source`, `/health`, serta ringkasan `/_sim/summary`.

### Tugas Spesifik Arhasya (VM B — Monitor + Nginx + Model)
- **Branch kerja:** `feat/m09-arhasya-monitor-deploy`
- **File yang diubah / dilengkapi:**
  - `deployment/nginx/loglab-monitor-stream.conf.template` (atau salin & catat config Nginx aktual tanpa secret di `docs/artefak/LogLab_M09_Deployment-Notes.md`).
  - `docs/artefak/LogLab_M09_Deployment-Notes.md` (bagian **Deployment VM B Monitor & Nginx**: konfigurasi Nginx, verifikasi `model.json`, hasil `peer_sim source`, prosedur rollback).
- **Yang harus dikerjakan via SSH di VM B & Host Laptop B:**
  1. Salin `monitor/` + `ca.crt` ke `~/bundle/` di VM B, jalankan `make dev-setup` lalu `sudo make setup-monitor LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1`.
  2. Verifikasi `/var/lib/loglab/model.json` dan `.sha256` terpasang dan terbaca oleh `loglab-svc` (cek di dashboard `/` status model bukan `model_missing`).
  3. Di **Host Laptop B**, pasang Nginx menggunakan `deployment/nginx/loglab-monitor-stream.conf.template` (port `8443` -> VM B `172.16.202.22:8443`), uji `sudo nginx -t && sudo systemctl reload nginx`.
  4. **Uji mandiri tanpa VM A (dari terminal Host Laptop B / client lain melewati Nginx):**
     ```bash
     .venv/bin/python -m loglab.peer_sim source \
       --monitor-url https://<IP_HOST_B>:8443 --ca <PATH_CA> \
       --token <TOKEN> --scenario all
     ```
     Buka browser ke `https://<IP_HOST_B>:8443/`, login sebagai `operator`, dan pastikan `SC-01`..`SC-06` tampil dengan hasil Rules dan ML.
  5. **Uji rollback:** Catat langkah kembali ke commit/tag sebelumnya + restart `loglab-monitor` + verifikasi `/health`.
- **Evidence yang disetor:** Screenshot dashboard Monitor + VMware VM B + output `nginx -t`, `systemctl status loglab-monitor`, dan output JSON `peer_sim source`.

---

## Modul 10 — Monitoring, Logging & Health Check

**Tujuan:** Membuat sistem mudah diamati (health check, log terstruktur tanpa kebocoran secret, latency, serta perbedaan kondisi sehat vs gagal).

### Tugas Spesifik Erna (VM A — Source)
- **Branch kerja:** `feat/m10-erna-observability`
- **File yang harus dibuat / diubah:**
  1. **Buat `scripts/check_source_health.py`:** Script Python stdlib yang menerima `--url https://...:8443`, `--ca /etc/loglab/ca.crt`, dan `--db /var/lib/loglab/source.sqlite3` (opsional, jika dijalankan dengan akses baca DB) lalu mencetak 1 baris status terstruktur (JSON): `timestamp`, `service`, `http_status`, `health_latency_ms`, `outbox_pending`, `outbox_held`, `accepted_local` — **dilarang mencetak username, password, atau token**.
  2. **Ubah `src/loglab/sender.py` (logging terstruktur aman):** Pastikan log error/retry di `Sender` (`log.warning` / `log.info`) mencetak `event_id`, `sequence`, `attempt`, dan `reason` yang aman, serta memverifikasi tidak pernah mencetak `source_token` atau payload akun.
  3. **Tambah tes di `tests/test_sender.py`:** Tambah test `test_sender_logs_contain_no_secrets_on_retry_or_hold` yang menangkap `self.assertLogs("loglab.sender")` dan memastikan token/payload tidak muncul di log.
- **Yang harus dikerjakan & diuji mandiri di VM A:**
  1. Jalankan `scripts/check_source_health.py` saat `loglab-source` hidup (**normal-state**), lalu hentikan `loglab-source` (`sudo systemctl stop loglab-source`) dan jalankan ulang (**failure-state**), lalu hidupkan kembali.
  2. Jalankan `journalctl -u loglab-source -n 50 --no-pager` saat `peer_sim monitor` diset ke `down_503` untuk merekam log retry Source.
  3. Catat `free -h`, `df -h`, dan `ps -o pid,rss,comm -C python` ke sheet `Health Check`, `Log Observation`, dan `Metrics` milik Source.

### Tugas Spesifik Arhasya (VM B — Monitor + ML)
- **Branch kerja:** `feat/m10-arhasya-observability`
- **File yang harus dibuat / diubah:**
  1. **Ubah `src/loglab/monitor_app.py` (`analysis_loop`):** Catat durasi setiap putaran analisis (`duration_ms`), jumlah `sealed`, `rules`, `ml`, serta `model_version` via `log.info(...)` hanya ketika ada pekerjaan yang diproses (`sealed + rules + ml > 0`) atau error, sehingga log tidak penuh *noise* setiap 5 detik.
  2. **Buat `scripts/check_monitor_health.py`:** Script yang mengecek `GET /health` + mengukur response time `curl`-setara, serta (bila diberi `--db`) melaporkan jumlah `monitor_events`, `snapshots` per quality (`READY`/`INCOMPLETE`/`STALE`/`OPEN`), dan `analysis_results` per status (`succeeded`/`failed`/`ineligible`).
  3. **Tambah tes di `tests/test_monitor_app.py`:** Uji bahwa `/health` dan `analysis_loop` mencatat durasi/status tanpa membocorkan `source_token` maupun cookie sesi operator.
- **Yang harus dikerjakan & diuji mandiri di VM B:**
  1. Uji normal-state vs failure-state (`sudo systemctl stop loglab-monitor`), catat status & time total `curl -w "status=%{http_code} time=%{time_total}\n"`.
  2. Kirim skenario `SC-01`..`SC-06` lewat `peer_sim source`, ambil cuplikan `journalctl -u loglab-monitor -n 50`, `free -h`, `df -h`, dan `inference_ms`.
  3. Gabungkan sheet Source (dari Erna) + Monitor (dari Arhasya) menjadi `docs/artefak/LogLab_M10_Monitoring-Evidence.xlsx`.

---

## Modul 11 — Automation Lokal

**Tujuan:** Membuat 1 perintah pipeline lokal (`build -> test -> check -> deploy -> smoke test`) yang **otomatis berhenti** jika salah satu tahap gagal (termasuk verifikasi checksum model untuk Monitor).

### Tugas Spesifik Erna (VM A — Source)
- **Branch kerja:** `feat/m11-erna-automation`
- **File yang harus dibuat / diubah:**
  1. **Buat `scripts/pipeline_source.sh` (`chmod +x`):**
     - Tahap 1 (*Check & Test*): jalankan `python3 scripts/check_contract.py`, `make test`, dan `bash -n deployment/source/setup.sh`. Jika exit code `!= 0`, langsung stop (`set -euo pipefail`) — deploy tidak boleh berjalan!
     - Tahap 2 (*Deploy ke VM A*): jika argumen `VM_HOST` diberikan, jalankan `rsync -az src/ config/ deployment/source/ "$VM_HOST:~/LogLab/"` dan `ssh "$VM_HOST" "sudo systemctl restart loglab-source"`.
     - Tahap 3 (*Smoke Test*): panggil `GET /health` VM A + jalankan `scripts/check_source_health.py`.
  2. **Ubah `Makefile`:** Tambahkan target `pipeline-source` yang memanggil `bash scripts/pipeline_source.sh`.
  3. **Tambah tes statis di `tests/test_deployment_source.py`:** Pastikan `scripts/pipeline_source.sh` lolos `bash -n`, memakai `set -euo pipefail`, dan tidak berisi secret/IP hardcoded privat.
- **Evidence yang disetor:** Log run sukses (`exit 0`) dan log simulasi gagal (buat 1 assert di tes gagal sementara, buktikan tahap deploy tidak tereksekusi).

### Tugas Spesifik Arhasya (VM B — Monitor)
- **Branch kerja:** `feat/m11-arhasya-automation`
- **File yang harus dibuat / diubah:**
  1. **Buat `scripts/pipeline_monitor.sh` (`chmod +x`):**
     - Tahap 1 (*Check, Test & Model Gate*): jalankan `python3 scripts/check_contract.py`, `make test`, dan verifikasi integritas paket model `sha256sum -c models/baseline-v1/model.json.sha256` (harus `OK` sebelum deploy!).
     - Tahap 2 (*Deploy ke VM B*): `rsync` ke `VM_HOST` + pastikan `model.json` & `.sha256` di `/var/lib/loglab/` cocok checksumnya, lalu `sudo systemctl restart loglab-monitor`.
     - Tahap 3 (*Smoke Test + Smoke Inference*): cek `GET /health` VM B + jalankan `peer_sim source --scenario SC-01,SC-04` -> verifikasi tidak ada error dan Nginx `nginx -t` bersih.
  2. **Ubah `Makefile`:** Tambahkan target `pipeline-monitor` yang memanggil `bash scripts/pipeline_monitor.sh`.
  3. **Tambah tes statis di `tests/test_deployment.py`:** Pastikan `scripts/pipeline_monitor.sh` lolos `bash -n`, memeriksa checksum model sebelum deploy, dan memakai `set -euo pipefail`.
- **Evidence yang disetor:** Log run sukses & run gagal (ketika checksum model / tes dibuat gagal) + gabungkan ke `docs/artefak/LogLab_M11_Automation-Workflow.md` & `.pdf`.

---

## Modul 12 — System Security & Hardening

**Tujuan:** Mengaudit exposure port, user privilege, izin file secret, serta konfigurasi proxy/firewall dengan bukti **before-after**.

### Tugas Spesifik Erna (VM A — Source)
- **Branch kerja:** `feat/m12-erna-hardening`
- **File yang harus dibuat / diubah:**
  1. **Buat `scripts/audit_source_security.sh`:** Script read-only di VM A yang memeriksa dan mencetak pass/fail untuk:
     - `ss -lntup` (pastikan hanya port `22` dan `8443` yang listen, SQLite tidak pernah listen TCP)
     - User proses `loglab-source` adalah `loglab-svc` (bukan `root`)
     - Mode file & direktori `/etc/loglab` (`0750`), `source.env` (`0600`), `tls.key` (`0640`), `test-accounts.json` (`0600`), `/var/lib/loglab` (`0700`)
     - Tidak ada `/etc/loglab/ca.key` di VM A
     - `loglab-svc` tidak dapat membaca `/home/loglab/.ssh`
     - Status aturan `nft list ruleset` (`policy drop` pada `input` dan `forward`)
  2. **Ubah `deployment/source/setup.sh` / `source.nft`:** *(jika ada temuan izin/rule yang meleset saat audit di VM A)*.
- **Yang harus dikerjakan & dicatat:** Jalankan audit sebelum firewall/hardening diaktifkan (*before*), aktifkan hardening penuh, lalu jalankan ulang (*after*). Setor hasil ke Sheet 1–3 untuk VM A.

### Tugas Spesifik Arhasya (VM B — Monitor + Nginx)
- **Branch kerja:** `feat/m12-arhasya-hardening`
- **File yang harus dibuat / diubah:**
  1. **Buat `scripts/audit_monitor_security.sh`:** Script read-only di VM B yang memeriksa:
     - `ss -lntup` (hanya `22`, `8443`; tidak ada port database/debug terbuka)
     - User proses `loglab-monitor` adalah `loglab-svc`
     - Mode `/etc/loglab` (`0750`), `monitor.env` (`0600`), `tls.key` (`0640`), `/var/lib/loglab` (`0700`), `/var/backups/loglab` (`0700`), `model.json` & `.sha256` (`0640` milik `loglab-svc`)
     - Tidak ada `ca.key` di VM B dan `loglab-svc` tidak bisa baca `.ssh`
     - Header keamanan HTTP dashboard (`/login` pada Monitor): `Content-Security-Policy`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`
     - Pada Nginx (`deployment/nginx/loglab-monitor-https.conf.template` jika dipakai): `server_tokens off`, `client_max_body_size 16k`, `proxy_ssl_verify on`.
  2. **Tambah tes keamanan di `tests/test_deployment.py` / `tests/test_console.py`:** Pastikan header CSP/Cache-Control dan permission check tercatat.
- **Evidence yang disetor:** Gabungkan temuan before-after VM A + VM B ke `docs/artefak/LogLab_M12_Hardening-Checklist.xlsx` (Sheet `Baseline`, `Hardening`, `Verification`).

---

## Modul 13 — Failure Simulation & Recovery

**Tujuan:** Menguji skenario kegagalan aman pada service masing-masing, membuktikan mekanisme fallback/ketahanan, serta memverifikasi backup & restore SQLite.

### Tugas Spesifik Erna (VM A — Source Backup + Outage 60 Detik)
- **Branch kerja:** `feat/m13-erna-recovery`
- **File yang harus dibuat / diubah (melengkapi gap di `deployment/source/`):**
  1. **Buat `deployment/source/loglab-source-backup.service` & `deployment/source/loglab-source-backup.timer`:** Meniru `deployment/monitor/loglab-monitor-backup.*`, menjalankan `loglab.backup --source /var/lib/loglab/source.sqlite3 --destination /var/backups/loglab/source-daily.sqlite3` sebagai `loglab-svc` (`OnCalendar=daily`, `Persistent=true`).
  2. **Buat `deployment/source/restore_drill.py`:** Meniru `deployment/monitor/restore_drill.py` untuk menguji restore `/var/backups/loglab/source-daily.sqlite3` ke folder temporer terisolasi: memeriksa `PRAGMA integrity_check`, `user_version`, jumlah baris `auth_accounts`, `outbox` (`pending`/`acked`/`held`), `counters`, dan `meta`.
  3. **Ubah `deployment/source/setup.sh`:** Buat `/var/backups/loglab` (`0700` `loglab-svc:loglab-svc`), pasang & aktifkan unit backup timer, serta tambah `ReadWritePaths=/var/lib/loglab /var/backups/loglab` jika diperlukan.
  4. **Tambah tes di `tests/test_deployment_source.py`:** Tambah `BackupUnitTests` dan `SourceRestoreDrillTests` (setara dengan yang ada di `tests/test_deployment.py`).
- **Simulasi Failure Mandiri via SSH (menggunakan `peer_sim monitor`):**
  - **F-S1 (Outage 60 Detik):** Set `peer_sim monitor` ke `down_503`, lakukan 5 percobaan login di VM A (`outbox.state='pending'` = 5), catat waktu & status, tunggu 60 detik, kembalikan `peer_sim monitor` ke `normal`, ukur waktu sampai semua 5 event menjadi `acked` dan tersimpan 1x di `/_sim/summary`.
  - **F-S2 (Backup & Restore Drill Source):** Jalankan `sudo systemctl start loglab-source-backup.service` dan `.venv/bin/python deployment/source/restore_drill.py`, catat `HASIL: LULUS`.

### Tugas Spesifik Arhasya (VM B — Model Failure + Monitor Backup/Restore)
- **Branch kerja:** `feat/m13-arhasya-recovery`
- **File yang harus dibuat / diubah:**
  1. **Buat `scripts/drill_monitor_model_failure.sh` (atau helper Python):** Prosedur uji terkontrol yang memindahkan/merusak salinan uji `model.json` sementara (atau memakai DB/env uji), menjalankan `peer_sim source --scenario SC-04`, memverifikasi `analysis_results` menghasilkan `state='failed'` dengan `reason='model_unavailable:hash_mismatch'` (atau `model_missing`) dan **label = NULL**, lalu mengembalikan `model.json` asli, menjalankan `retry_failed()` / restart, dan memverifikasi hasil berubah menjadi `succeeded`.
  2. **Tambah CLI `retry-failed` di `src/loglab/model.py` (jika belum ada `if __name__ == "__main__":`)** agar operator/admin VM B bisa memicu `retry_failed(db_path, model_hash)` setelah memperbaiki `model.json` yang sempat korup, beserta tesnya di `tests/test_model.py`.
- **Simulasi Failure Mandiri via SSH (menggunakan `peer_sim source`):**
  - **F-M1 (Model Corrupt / Hilang):** Jalankan skenario di atas, ambil bukti UI/SQLite saat gagal vs setelah pulih + waktu recovery.
  - **F-M2 (Backup & Restore Drill Monitor):** Jalankan `sudo systemctl start loglab-monitor-backup.service`, lalu `.venv/bin/python deployment/monitor/restore_drill.py`, dan simulasikan uji file backup rusak (pada salinan `/tmp`) untuk membuktikan deteksi kegagalan.
- **Evidence yang disetor:** Gabungkan laporan F-S1, F-S2, F-M1, F-M2 (timeline, bukti saat gagal, langkah recovery, waktu pemulihan) menjadi `docs/artefak/LogLab_M13_Recovery-Report.md` & `.pdf`.

---

## Modul 14 — SLI, SLO & Reliability

**Tujuan:** Mengukur keandalan sistem secara kuantitatif dengan metrik SLI/SLO yang realistis untuk environment praktikum (`1 vCPU/1 GiB` untuk Source, `2 vCPU/2 GiB` untuk Monitor).

### Tugas Spesifik Erna (VM A — SLI/SLO Source)
- **Branch kerja:** `feat/m14-erna-sli-slo`
- **File yang harus dibuat / diubah:**
  1. **Buat `scripts/measure_source_slo.py`:** Script benchmark aman yang menembak `POST /api/v1/login` ke VM A (`--url`, `--ca`, `--username`, `--password-file` — baca dari file, bukan argumen CLI), menjalankan mis. `100` request pada laju `5 req/s`, lalu meng-output JSON & CSV mentah berisi:
     - `SLI-S1` (*Login Availability* saat normal & saat `peer_sim monitor` sedang `down_503`): `successful_auth_responses / total_requests` (SLO target: `>= 99%`).
     - `SLI-S2` (*Login Response p95 Latency*): p50 & p95 dalam `ms` (SLO target: `<= 250 ms`).
     - `SLI-S3` (*Backlog Recovery Time*): waktu dari `peer_sim monitor` kembali `normal` sampai `pending_count == 0` (SLO target: `<= 30 detik` untuk 50 event).
     - `Peak RSS` proses `loglab-source` (`<= 256 MiB` sesuai SRS `OP-04`).
  2. **Tambah unit test `tests/test_slo_scripts.py`:** Uji fungsi perhitungan persentil p50/p95 dan pemformatan CSV tanpa memerlukan VM aktif.

### Tugas Spesifik Arhasya (VM B — SLI/SLO Monitor & ML)
- **Branch kerja:** `feat/m14-arhasya-sli-slo`
- **File yang harus dibuat / diubah:**
  1. **Buat `scripts/measure_monitor_slo.py`:** Script wrapper pengukuran yang memanggil `loglab.peer_sim.run_load_test(...)` (mis. `300` event pada `5 req/s` melalui Nginx/HTTPS VM B), mengukur p95 siklus analisis (`seal -> rules -> ml`) dan `Peak RSS` `loglab-monitor`, lalu mengekspor CSV mentah + ringkasan JSON:
     - `SLI-M1` (*Ingest Success Rate* `POST /api/v1/events`): `>= 99%`.
     - `SLI-M2` (*Ingest Receipt p95 Latency*): `<= 1000 ms` (sesuai SRS `OP-04`).
     - `SLI-M3` (*Analysis & ML Inference Cycle p95*): `<= 5000 ms` dan `Peak RSS <= 768 MiB`.
  2. **Tambah unit test di `tests/test_slo_scripts.py`:** Uji agregasi statistik p95/success_rate dan deteksi gap bila target SLO terlewati.
- **Evidence yang disetor:** Gabungkan CSV mentah + analisis gap + rencana perbaikan ke `docs/artefak/LogLab_M14_Reliability-Evidence.xlsx` (Sheet `SLI & SLO Definition`, `Measurements`, `Evaluation`, `Improvement Plan`).

---

## Modul 15 — Integrated Engineering System (Konsolidasi & Uji Gabungan Nyata)

**Tujuan:** Membekukan fitur (zero fitur baru), menyatukan seluruh perubahan Erna & Arhasya ke `staging` lalu `production`, dan menjalankan **End-to-End Test 2 VM nyata** (baik `dev-remote` lintas 2 laptop terlebih dahulu maupun `vmware-host-only` 1 host untuk acceptance final).

### Tugas Spesifik Erna (VM A — Source)
1. **Buat `deployment/source/evidence.py`** (meniru pola `deployment/monitor/evidence.py`) yang menjalankan seluruh unit test Source + `check-contract` dan menyimpan log mentah privat di `~/loglab-evidence/erna-*.log`.
2. Pastikan seluruh PR M09–M14 sudah ter-merge ke `dev`, lakukan promosi `dev -> staging`, deploy commit yang sama di VM A.
3. Jalankan uji lintas VM nyata bersama Arhasya (`INT-01`, `INT-02`, `INT-03` pada [panduan bersama](bersama.md#menyatukan-pekerjaan)): login `SC-01`..`SC-06` melalui browser ke VM A, matikan Monitor 60 detik (`SC-07`), verifikasi nol duplikasi/kehilangan event.

### Tugas Spesifik Arhasya (VM B — Monitor)
1. Jalankan `deployment/monitor/evidence.py` pada commit integrasi yang sama.
2. Verifikasi seluruh alur `INT-04`, `INT-05`, `INT-06`: seluruh skenario `SC-01`..`SC-06` berstatus `READY` di dashboard `/snapshots`, `SC-06` menunjukkan perbedaan `Rules=normal` vs `ML=suspicious`, `SC-08` menunjukkan `OPEN`/`INCOMPLETE`/`STALE` tidak dilabeli `normal`, serta `restore_drill.py` lulus.
3. Bersama Erna, tandatangani PR promosi `staging -> production`.

### Titik Gabung Integrator (M15)
- Buat tag final candidate: `git tag -a final-candidate -m "Final engineering system candidate" && git push origin final-candidate`.
- Susun `docs/artefak/LogLab_M15_Final-Engineering-System.md` & `.pdf` (Final Technical Documentation, checklist acceptance criteria `EP/AA/ML/UI/OP`, known issues/future work, serta Demo Plan).

---

## Modul 16 — Demonstration & Technical Defense

**Tujuan:** Membuktikan sistem berjalan nyata di dua VM (bukan localhost tunggal) dan mempertanggungjawabkan keputusan engineering per individu.

### Pembagian Defense Individu (Wajib Dikuasai Masing-Masing)

| Topik Defense | Yang Dijelaskan **Erna (VM A — Source)** | Yang Dijelaskan **Arhasya (VM B — Monitor + Nginx + ML)** |
| --- | --- | --- |
| **1. Arsitektur & Kontrak** | Mengapa login (`SourceService._record`) harus langsung commit ke outbox lokal & tidak boleh bergantung pada hidup-matinya VM Monitor (`EP-02`) | Mengapa ingest (`_store_event`) wajib commit SQLite dulu sebelum membalas receipt (`EP-03`/`EP-04`), dan bagaimana Nginx `stream`/HTTPS memisahkan port eksternal |
| **2. Live Demo Alur Utama** | Membuka `https://<VM_A>:8443/login`, menjalankan login normal (`SC-01`), typo (`SC-02`), serangan (`SC-04`), dan menunjukkan antrean outbox + watermark ACK | Membuka dashboard `https://<VM_B>:8443/`, menunjukkan perbedaan **Rules (`rules-v1`) vs ML (`lr-baseline-1.0.0`)** pada `SC-04`..`SC-06`, serta status `OPEN`/`INCOMPLETE` (`SC-08`) |
| **3. Keputusan Engineering & Trade-off** | Mengapa pseudonim HMAC (`LOGLAB_PSEUDONYM_KEY`) hanya disimpan di VM A dan mengapa `Sender` memakai file lock (`sender.lock`) dengan 1 worker Uvicorn | Mengapa model ML diserialisasi ke JSON numerik + SHA-256 (`model.json`) tanpa `scikit-learn`/`pickle` di VM, dan mengapa Quality Gate (`MAX_CLOCK_OFFSET_MS = 2000`) mencegah *false-normal* |
| **4. Bukti Reliability & Security** | Menunjukkan bukti **SC-07 outage 60 detik**, `nftables` VM A (`source.nft`), serta `deployment/source/restore_drill.py` | Menunjukkan bukti **simulasi model rusak (`failed`, bukan normal)**, `deployment/monitor/restore_drill.py`, audit header/izin, dan hasil SLI/SLO (`M14`) |

### Paket Final Submission (`LogLab_M16_Final-Submission`)
- Pastikan tag rilis final (`v1.1.0` atau `final-candidate`) sama persis dengan versi yang didemonstrasikan.
- Siapkan `README-FINAL.pdf`, daftar artefak lengkap Modul 1–16 (Lampiran B), evidence demo aman (tanpa secret/key/password), serta catatan technical defense masing-masing anggota.
