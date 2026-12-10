# Pembagian Tugas Tim: Modul 8 s.d. Modul 16 (Spesifik & Lengkap per VM)

<a href="../../README.md"><kbd>README</kbd></a> <a href="index.md"><kbd>Daftar Tugas Awal</kbd></a> <a href="erna.md"><kbd>Panduan Erna</kbd></a> <a href="arhasya.md"><kbd>Panduan Arhasya</kbd></a> <a href="../PENGEMBANGAN-TERDISTRIBUSI.md"><kbd>1 Laptop = 1 VM (SSH/Nginx)</kbd></a> <a href="../STUDY-CASE.md"><kbd>Study Case SC-01..08</kbd></a>

Dokumen ini adalah panduan kerja langkah demi langkah untuk **Modul 8 sampai Modul 16** (sesuai *Modul Praktikum Rekayasa Sistem*), dipecah tegas ke **2 anggota berdasarkan VM masing-masing** tanpa ada bagian yang dibiarkan mengambang:

- **Erna** — Pemilik **VM A (`LogLab-Source-Erna`) / Service `Source`**
- **Arhasya** — Pemilik **VM B (`LogLab-Monitor-Arhasya`) / Service `Monitor` + Nginx + ML Runtime**
- **Integrator (`sedam-or`)** — Review PR, pembekuan tag Git (`baseline-v1`, `final-candidate`), dan kompilasi lembar artefak final tim (`LogLab_M08..M16`).

![Peta Pembagian Tugas Modul 8 sampai Modul 16](../architecture/assets/learning/modul-8-16-roadmap.png)

[Sumber Mermaid](../architecture/assets/learning/modul-8-16-roadmap.mmd).

---

## Aturan Baku Kerja Mandiri (Wajib Dipatuhi di Setiap Modul)

1. **1 Laptop = 1 VM lewat SSH:** Erna cukup menyalakan VM A di laptop Erna; Arhasya cukup menyalakan VM B di laptop Arhasya. Gunakan `peer_sim` ([panduan terdistribusi](../PENGEMBANGAN-TERDISTRIBUSI.md)) agar tidak perlu menunggu VM anggota lain.
2. **Jangan pernah mengarahkan `systemd` ke `/tmp/`:** Unit `loglab-source.service` dan `loglab-monitor.service` memakai `PrivateTmp=true` dan `ProtectHome=read-only`. Jika memakai `peer_sim monitor` dengan `--auto-tls-dir`, selalu salin `ca.crt` ke `/etc/loglab/peer-ca.crt` (`sudo install -m 0644 -o root -g loglab-svc ...`).
3. **Izin file env privat:** `/etc/loglab/source.env` dan `/etc/loglab/monitor.env` berizin `0600` milik `root:root`. Jalankan perintah `peer_sim` yang membaca `/etc/loglab/*.env` dengan `sudo`, atau gunakan `--token` / salinan env uji sementara di luar Git.
4. **Jangan menyentuh file milik peran lain tanpa koordinasi:** Erna bekerja di `deployment/source/`, `src/loglab/source_*`, `sender.py`, `scripts/*_source*`; Arhasya bekerja di `deployment/monitor/`, `deployment/nginx/`, `src/loglab/monitor_*`, `model.py`, `console.py`, `scripts/*_monitor*`.
5. **Setiap selesai 1 modul:** jalankan `make check-contract` dan `make test`, commit pada branch modul terkait, buka PR ke `dev`, dan isi tabel bukti di bagian bawah [erna.md](erna.md#catatan-hasil) / [arhasya.md](arhasya.md#catatan-hasil).

---

## Daftar Artefak Modul 8–16

| Modul | Topik | Nama File Artefak | Sheet / Isi Minimum | PIC Utama |
| --- | --- | --- | --- | --- |
| **M08** | Engineering Baseline Review | `docs/artefak/LogLab_M08_Baseline-Review.md` + `.pdf` | Versi/tag, status requirement & design, status build/container, temuan review, backlog pasca-UTS | Bersama |
| **M09** | System Deployment | `docs/artefak/LogLab_M09_Deployment-Notes.md` + `.pdf` | Target env, langkah deploy, config service/Nginx, verifikasi akses dari client lain, rollback | Erna + Arhasya |
| **M10** | Monitoring, Logging & Health Check | `docs/artefak/LogLab_M10_Monitoring-Evidence.xlsx` | Sheet 1 `Health Check`, Sheet 2 `Log Observation`, Sheet 3 `Metrics`, Sheet 4 `Incident Observation` | Erna + Arhasya |
| **M11** | Automation Lokal | `docs/artefak/LogLab_M11_Automation-Workflow.md` + `.pdf` | Trigger, tahap build, test/check, deploy, evidence run sukses, evidence run gagal | Erna + Arhasya |
| **M12** | System Security & Hardening | `docs/artefak/LogLab_M12_Hardening-Checklist.xlsx` | Sheet 1 `Baseline`, Sheet 2 `Hardening`, Sheet 3 `Verification` | Erna + Arhasya |
| **M13** | Failure Simulation & Recovery | `docs/artefak/LogLab_M13_Recovery-Report.md` + `.pdf` | Skenario, kondisi awal, timeline, evidence gagal, langkah recovery, hasil verifikasi, perbaikan | Erna + Arhasya |
| **M14** | SLI, SLO & Reliability | `docs/artefak/LogLab_M14_Reliability-Evidence.xlsx` | Sheet 1 `SLI & SLO Definition`, Sheet 2 `Measurements`, Sheet 3 `Evaluation`, Sheet 4 `Improvement Plan` | Erna + Arhasya |
| **M15** | Integrated Engineering System | `docs/artefak/LogLab_M15_Final-Engineering-System.md` + `.pdf` | Final tag, Final Tech Docs, status acceptance EP/AA/ML/UI/OP, known issues, demo plan | Bersama |
| **M16** | Demonstration & Technical Defense | `LogLab_M16_Final-Submission/` + `README-FINAL.pdf` | README-FINAL, referensi final tag, Lampiran B (M01–M16), demo evidence, catatan defense | Individu + Tim |

---

## Modul 8 — Engineering Baseline Review (Baseline v1 / UTS)

**Tujuan:** Membekukan baseline tanpa menambah fitur baru, membuktikan clone bersih di VM bisa dibangun ulang dari awal, dan menyusun backlog perbaikan yang akan dikerjakan pada Modul 9–14.

![Diagram Alur Modul 8 Baseline Review](../architecture/assets/learning/m08-baseline-review.png)

[Sumber Mermaid](../architecture/assets/learning/m08-baseline-review.mmd).

### Tugas Spesifik Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `docs/m08-erna-baseline-review`
- **File yang diubah:**
  1. `docs/tugas/erna.md` — isi tabel `## Catatan hasil` dengan output aktual perintah di bawah (jangan mengisi status "Lulus" sebelum perintah dijalankan).
  2. `docs/artefak/LogLab_M08_Baseline-Review.md` — buat/lengkapi bagian **Baseline VM A Source**:
     - Tabel traceability `EP-01`..`EP-07` menuju simbol kode persis:
       - `POST /api/v1/login` & `POST /login` -> `src/loglab/source_app.py` (`create_app`)
       - Auth & outbox transaksi -> `src/loglab/source_service.py` (`SourceService.login`, `_record`)
       - Pengiriman & watermark ACK -> `src/loglab/sender.py` (`Sender.run_once`, `_deliver`, `build_status`)
     - Catat **Temuan Backlog Source (wajib ditutup di M09–M14)**:
       1. *(Major)* `deployment/source/` belum memiliki unit backup harian (`loglab-source-backup.service`/`.timer`) dan `restore_drill.py` (target M13).
       2. *(Major)* `deployment/source/setup.sh` belum pernah dijalankan di guest Debian 13 nyata (target M09).
       3. *(Minor)* Belum ada `deployment/source/evidence.py` dan script observability/SLO Source (target M10/M14/M15).
- **Perintah SSH di VM A:**
  ```bash
  rm -rf /tmp/LogLab-m08-check
  git clone --branch dev https://github.com/sedam-or/Log-lab.git /tmp/LogLab-m08-check
  cd /tmp/LogLab-m08-check
  make dev-setup
  make check-contract
  make first-check ROLE=source
  make test
  ```
- **Bukti wajib:** Simpan log output utuh di `~/loglab-evidence/m08-erna.log` (privat) dan tulis commit SHA + ringkasan pass/fail ke `erna.md`.

### Tugas Spesifik Arhasya (VM B — `LogLab-Monitor-Arhasya`)
- **Branch Git:** `docs/m08-arhasya-baseline-review`
- **File yang diubah:**
  1. `docs/tugas/arhasya.md` — perbarui bagian `## Catatan hasil` (baris uji `test_ml_pipeline.py` dan ketersediaan `models/baseline-v1/model.json`).
  2. `docs/artefak/LogLab_M08_Baseline-Review.md` — isi bagian **Baseline VM B Monitor & ML**:
     - Tabel traceability `AA-01`..`AA-05`, `ML-01`..`ML-06`, `UI-01`..`UI-05`:
       - Ingest & idempotensi -> `src/loglab/monitor_app.py` (`_store_event`, `_store_status`)
       - Window & rules -> `src/loglab/features.py` (`compute_features`), `src/loglab/analysis.py` (`seal_due_snapshots`, `evaluate_quality`, `apply_rules`)
       - Model & console -> `src/loglab/model.py` (`load_model`, `predict`, `infer_pending`), `src/loglab/console.py` (`Console`)
     - Catat **Temuan Backlog Monitor (wajib ditutup di M09–M14)**:
       1. *(Major)* `deployment/monitor/setup.sh`, Nginx `dev-remote`, dan pembacaan `/var/lib/loglab/model.json` belum diverifikasi langsung di VM B Debian 13 (target M09).
       2. *(Minor)* `analysis_loop` di `monitor_app.py` belum mencatat durasi milidetik (`sealed`/`rules`/`ml`) untuk observabilitas (target M10).
       3. *(Minor)* Belum ada skrip simulasi model korup & pengukuran SLI/SLO beban uji (target M13/M14).
- **Perintah SSH di VM B:**
  ```bash
  rm -rf /tmp/LogLab-m08-check
  git clone --branch dev https://github.com/sedam-or/Log-lab.git /tmp/LogLab-m08-check
  cd /tmp/LogLab-m08-check
  make dev-setup
  make check-contract
  make first-check ROLE=monitor
  make test
  sha256sum -c models/baseline-v1/model.json.sha256
  ```
- **Bukti wajib:** Simpan log di `~/loglab-evidence/m08-arhasya.log` + catat versi Python (`python3 --version`), commit SHA, dan hasil `sha256sum`.

### Titik Gabung Integrator (M08)
- Integrator review kedua PR, lalu membekukan baseline:
  ```bash
  git tag -a baseline-v1 -m "UTS baseline v1"
  git push origin baseline-v1
  ```
- Ekspor `docs/artefak/LogLab_M08_Baseline-Review.pdf`.

---

## Modul 9 — System Deployment (`systemd` + `dev-remote` + Nginx)

**Tujuan:** Memasang aplikasi sebagai service permanen di masing-masing VM, menguji akses dari client lain lewat HTTPS (dan Nginx untuk Monitor), serta membuktikan rollback ke tag/commit sebelumnya.

![Diagram Alur Modul 9 System Deployment dan Nginx](../architecture/assets/learning/m09-deployment-nginx.png)

[Sumber Mermaid](../architecture/assets/learning/m09-deployment-nginx.mmd).

### Tugas Spesifik Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `feat/m09-erna-source-deploy`
- **File yang diubah / dilengkapi:**
  1. `docs/artefak/LogLab_M09_Deployment-Notes.md` — buat/isi bagian **VM A Source** berisi:
     - Identitas VM (hostname `loglab-source`, IP sesi aktual, RAM/disk dari `free -h` & `df -h`, versi Python/Debian).
     - Langkah provisioning memakai `make lab-bundle --profile dev-remote` & `sudo make setup-source`.
     - Hasil verifikasi akses login dari browser host Erna + pengiriman event ke `peer_sim monitor`.
     - Prosedur **Rollback Source** tertulis langkah demi langkah (`git switch --detach <tag-sebelumnya>` -> `sudo systemctl restart loglab-source` -> cek `/health`).
  2. `deployment/source/setup.sh` — hanya ubah jika menemukan bug nyata saat menjalankan di Debian 13 VM A (catat alasannya).
- **Langkah Eksekusi & Uji Mandiri via SSH di Laptop Erna:**
  1. Di laptop/VM A, buat bundle `dev-remote`:
     ```bash
     cd ~/LogLab && git fetch origin && git switch dev && git pull --ff-only
     python3 scripts/make_lab_bundle.py \
       --out ~/loglab-bundle-erna \
       --profile dev-remote \
       --monitor-url https://127.0.0.1:9443 \
       --source-san IP:<IP_VM_A_YANG_DIAKSES_HOST>
     ```
  2. Salin bagian Source ke `~/bundle/` lalu jalankan instalasi resmi:
     ```bash
     mkdir -p ~/bundle && cp -r ~/loglab-bundle-erna/source ~/loglab-bundle-erna/ca.crt ~/bundle/
     make dev-setup
     sudo make setup-source LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1
     rm -rf ~/bundle
     ```
  3. Jalankan `peer_sim monitor` (memakai cert/key Monitor dari `~/loglab-bundle-erna/monitor/` agar CA langsung cocok tanpa salin CA baru!):
     ```bash
     .venv/bin/python -m loglab.peer_sim monitor \
       --host 127.0.0.1 --port 9443 \
       --cert ~/loglab-bundle-erna/monitor/tls.crt \
       --key ~/loglab-bundle-erna/monitor/tls.key \
       --env-file ~/loglab-bundle-erna/source/source.env
     ```
  4. Dari **terminal Laptop Erna (client lain)**, uji `/health` dan login dengan kredensial dari `~/loglab-bundle-erna/KREDENSIAL-PRIVAT.txt`:
     ```bash
     curl --cacert ~/loglab-bundle-erna/ca.crt https://<IP_VM_A>:8443/health
     curl --cacert ~/loglab-bundle-erna/ca.crt -H 'Content-Type: application/json' \
       -d '{"username":"demo-user-01","password":"<PASSWORD_DEMO>"}' \
       https://<IP_VM_A>:8443/api/v1/login
     curl --cacert ~/loglab-bundle-erna/ca.crt https://<IP_VM_A>:9443/_sim/summary # atau dari VM A ke 127.0.0.1:9443
     ```
  5. **Uji Rollback:** `git tag m09-test-prev HEAD~1` (atau `baseline-v1`), checkout ke `baseline-v1` di clone uji atau sementara di `~/LogLab`, jalankan `sudo systemctl restart loglab-source`, verifikasi `/health` `ready`, lalu `git switch dev && sudo systemctl restart loglab-source`.
- **Bukti wajib:** Screenshot layar VMware VM A, output `systemctl status loglab-source`, output `curl /health`, output `/_sim/summary` (`stored_count >= 1`), dan log uji rollback.

### Tugas Spesifik Arhasya (VM B — `LogLab-Monitor-Arhasya` + Nginx + Model)
- **Branch Git:** `feat/m09-arhasya-monitor-deploy`
- **File yang diubah / dilengkapi:**
  1. `docs/artefak/LogLab_M09_Deployment-Notes.md` — isi bagian **VM B Monitor + Nginx**:
     - Identitas VM (`loglab-monitor`, IP, `free -h`, `df -h`).
     - Konfigurasi Nginx aktual yang dipakai di Laptop B (merujuk [deployment/nginx/loglab-monitor-stream.conf.template](../../deployment/nginx/loglab-monitor-stream.conf.template) atau `https.conf.template`, tanpa secret).
     - Verifikasi `/var/lib/loglab/model.json` & `.sha256` aktif di dashboard.
     - Hasil replay `peer_sim source --scenario all` dari luar VM B melewati Nginx.
     - Prosedur **Rollback Monitor & Model** (rollback kode tag + rollback `model.json` manual + `sudo systemctl restart loglab-monitor`).
- **Langkah Eksekusi & Uji Mandiri via SSH di Laptop Arhasya:**
  1. Buat bundle `dev-remote` dengan IP/DNS Laptop B (Nginx) masuk ke `--monitor-san`:
     ```bash
     python3 scripts/make_lab_bundle.py \
       --out ~/loglab-bundle-arhasya \
       --profile dev-remote \
       --monitor-url https://<IP_LAN_ATAU_VPN_LAPTOP_B>:8443 \
       --monitor-san IP:<IP_LAN_ATAU_VPN_LAPTOP_B>,DNS:loglab-monitor.internal
     ```
  2. Di dalam **VM B**, salin `monitor/` + `ca.crt` ke `~/bundle/`, lalu pasang service + baseline model:
     ```bash
     make dev-setup
     sudo make setup-monitor LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1
     sudo ls -l /var/lib/loglab/model.json /var/lib/loglab/model.json.sha256
     ```
  3. Di **Host Laptop B**, pasang Nginx mengikuti [deployment/nginx/README.md](../../deployment/nginx/README.md):
     ```bash
     sudo nginx -t && sudo systemctl reload nginx
     curl --cacert ~/loglab-bundle-arhasya/ca.crt https://<IP_LAN_ATAU_VPN_LAPTOP_B>:8443/health
     ```
  4. **Uji mandiri tanpa VM A** — kirim `SC-01`..`SC-08` dari Laptop B melewati Nginx ke VM B:
     ```bash
     .venv/bin/python -m loglab.peer_sim source \
       --monitor-url https://<IP_LAN_ATAU_VPN_LAPTOP_B>:8443 \
       --ca ~/loglab-bundle-arhasya/ca.crt \
       --env-file ~/loglab-bundle-arhasya/source/source.env \
       --state-file ~/peer-arhasya-state.json \
       --scenario all
     ```
  5. Tunggu 5 detik, buka `https://<IP_LAN_ATAU_VPN_LAPTOP_B>:8443/` di browser, login memakai kredensial `operator` dari `KREDENSIAL-PRIVAT.txt`, pastikan dashboard menampilkan `model_version = lr-baseline-1.0.0` dan snapshot `READY` untuk `SC-01`..`SC-07`.
  6. **Uji Rollback:** Lakukan checkout sementara ke `baseline-v1`, restart `loglab-monitor`, pastikan `/health` tetap `ready`, lalu kembali ke `dev` dan restart ulang.
- **Bukti wajib:** Screenshot dashboard Monitor (memperlihatkan `lr-baseline-1.0.0` dan `SC-06` Rules vs ML), output `nginx -t`, `systemctl status loglab-monitor`, dan output JSON `peer_sim source`.

---

## Modul 10 — Monitoring, Logging & Health Check

**Tujuan:** Menjamin service memiliki health check yang akurat, log terstruktur bebas secret, dan data metrik kondisi sehat vs gagal (*normal-state* vs *failure-state*).

![Diagram Alur Modul 10 Monitoring dan Health Check](../architecture/assets/learning/m10-monitoring-health.png)

[Sumber Mermaid](../architecture/assets/learning/m10-monitoring-health.mmd).

### Tugas Spesifik Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `feat/m10-erna-observability`
- **File yang wajib dibuat / diubah:**
  1. **Buat `scripts/check_source_health.py`:**
     - Argumen CLI: `--url` (default `https://127.0.0.1:8443`), `--ca` (default `/etc/loglab/ca.crt`), `--db` (opsional Path ke `source.sqlite3`), `--timeout` (default `3.0`).
     - Perilaku: melakukan HTTPS `GET <url>/health`, mengukur `health_latency_ms` dengan `time.monotonic()`. Jika `--db` diberikan dan bisa dibaca, kueri SQLite read-only (`SELECT state, COUNT(*) FROM outbox GROUP BY state` serta `SELECT key, value FROM counters`) tanpa pernah membaca `auth_accounts`.
     - Keluaran JSON tepat satu objek ke stdout:
       `{"timestamp", "component": "loglab-source", "reachable": bool, "http_status": int|null, "state": str|null, "health_latency_ms": float, "outbox": {"pending": int, "acked": int, "held": int}|null, "counters": dict|null}`
     - Exit code: `0` jika `reachable=True` dan `state == "ready"`, selain itu `1`.
  2. **Ubah `src/loglab/sender.py`:**
     - Pada `Sender._schedule_retry` dan `Sender._hold`, tambahkan `log.warning("outbox_retry event_id=%s attempt=%d reason=%s", event_id, attempts, reason)` dan `log.error("outbox_held event_id=%s attempt=%d reason=%s", event_id, attempts + 1, reason)`.
     - Pada `Sender._ack`, tambahkan `log.info("outbox_acked event_id=%s receipt=%s", event_id, receipt_status)`.
     - Dilarang mencetak `source_token`, `payload_json`, `account_token`, atau username.
  3. **Tambah unit test di `tests/test_sender.py`:**
     - Tambah `test_sender_logs_are_structured_and_contain_no_secrets` memakai `self.assertLogs("loglab.sender", level="INFO")`, uji kasus retry (`503`), hold (`422`), dan ack (`200`), lalu pastikan `source_token` tidak ada di seluruh pesan log.
     - Tambah `tests/test_health_scripts.py` (bagian Source) untuk memverifikasi fungsi helper parsing & exit code `check_source_health.py`.
- **Langkah Eksekusi & Uji Mandiri di VM A:**
  1. Jalankan `sudo .venv/bin/python scripts/check_source_health.py --url https://127.0.0.1:8443 --ca /etc/loglab/ca.crt --db /var/lib/loglab/source.sqlite3` (**normal-state**).
  2. Jalankan `sudo systemctl stop loglab-source`, jalankan ulang `check_source_health.py` (**failure-state**, pastikan exit code `1` dan `reachable: false`), lalu `sudo systemctl start loglab-source`.
  3. Set `peer_sim monitor` ke `down_503`, lakukan 1 login, ambil log `journalctl -u loglab-source -n 30 --no-pager` (buktikan muncul `outbox_retry` tanpa token/password), lalu kembalikan ke `normal` dan buktikan muncul `outbox_acked`.
  4. Catat `free -h`, `df -h`, dan RSS memori `ps -o pid,rss,vsz,comm -u loglab-svc`.

### Tugas Spesifik Arhasya (VM B — `LogLab-Monitor-Arhasya`)
- **Branch Git:** `feat/m10-arhasya-observability`
- **File yang wajib dibuat / diubah:**
  1. **Ubah `src/loglab/monitor_app.py` (`analysis_loop` di dalam `create_app`):**
     - Bungkus pemanggilan `run_cycle` dengan `t0 = time.monotonic()`, hitung `duration_ms = round((time.monotonic() - t0) * 1000, 2)`.
     - Jika `res["sealed"] + res["rules"] + res["ml"] > 0`, catat `log.info("analysis_cycle duration_ms=%.2f sealed=%d rules=%d ml=%d", duration_ms, res["sealed"], res["rules"], res["ml"])` (menghindari spam log tiap 5 detik saat idle).
  2. **Buat `scripts/check_monitor_health.py`:**
     - Argumen CLI: `--url` (default `https://127.0.0.1:8443`), `--ca` (default `/etc/loglab/ca.crt`), `--db` (opsional Path ke `monitor.sqlite3`), `--timeout` (default `3.0`).
     - Mengukur `health_latency_ms` pada `GET <url>/health`, dan bila `--db` tersedia, membaca ringkasan `monitor_events` total, `snapshots` per `quality`, `analysis_results` per `(result_kind, state)`, serta `clock_offset_ms` dari `source_status` — tanpa membaca tabel `sessions` atau `operators`.
     - Exit code `0` jika `state == "ready"`, `1` jika gagal.
  3. **Tambah unit test di `tests/test_monitor_app.py`:**
     - Tambah test yang memastikan `analysis_loop` mencatat log `analysis_cycle` ketika ada snapshot baru dan tetap aman tanpa membocorkan token/cookie.
- **Langkah Eksekusi & Uji Mandiri di VM B:**
  1. Jalankan `curl -s -o /dev/null -w "status=%{http_code} time=%{time_total}\n" --cacert /etc/loglab/ca.crt https://127.0.0.1:8443/health` dan `sudo .venv/bin/python scripts/check_monitor_health.py --url https://127.0.0.1:8443 --ca /etc/loglab/ca.crt --db /var/lib/loglab/monitor.sqlite3`.
  2. Uji **failure-state** (`sudo systemctl stop loglab-monitor`, jalankan cek ulang -> exit code `1`, lalu nyalakan lagi).
  3. Jalankan `peer_sim source --scenario SC-01,SC-04,SC-05,SC-06`, ambil log `journalctl -u loglab-monitor -n 30 --no-pager` untuk melihat `analysis_cycle duration_ms=...`, serta catat `free -h`, `df -h`, dan RSS `loglab-svc`.
- **Artefak Tim (`LogLab_M10_Monitoring-Evidence.xlsx`):**
  - Sheet 1 (`Health Check`): Normal vs Failure (`loglab-source`, `loglab-monitor`, Nginx).
  - Sheet 2 (`Log Observation`): timestamp, component, severity, pesan aman (tanpa secret).
  - Sheet 3 (`Metrics`): `health_latency_ms`, `analysis_cycle duration_ms`, RSS RAM, disk usage.
  - Sheet 4 (`Incident Observation`): rekaman saat `down_503` / service stop & langkah diagnosis.

---

## Modul 11 — Automation Lokal

**Tujuan:** Membuat 1 perintah pipeline lokal (`check -> test -> deploy -> smoke test`) per service yang **gagal cepat (*fail-fast*)** jika tes atau checksum model tidak valid.

![Diagram Alur Modul 11 Automation Pipeline Lokal](../architecture/assets/learning/m11-automation-pipeline.png)

[Sumber Mermaid](../architecture/assets/learning/m11-automation-pipeline.mmd).

### Tugas Spesifik Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `feat/m11-erna-automation`
- **File yang wajib dibuat / diubah:**
  1. **Buat `scripts/pipeline_source.sh` (`chmod +x`):**
     - Wajib diawali `set -euo pipefail`.
     - Tahap 1 (*Quality Gate*): jalankan `python3 scripts/check_contract.py`, `.venv/bin/python -m unittest discover -s tests -p "test_source.py" -v`, `.venv/bin/python -m unittest discover -s tests -p "test_sender.py" -v`, dan `bash -n deployment/source/setup.sh`.
     - Tahap 2 (*Deploy Opsional ke VM A*): jika env `VM_HOST` diisi (mis. `VM_HOST=loglab@192.168.1.21`), jalankan `rsync -az --delete src/ "$VM_HOST:~/LogLab/src/"` dan `ssh "$VM_HOST" "sudo systemctl restart loglab-source"`.
     - Tahap 3 (*Smoke Test*): jika `SOURCE_URL` dan `CA_CERT` diisi, jalankan `.venv/bin/python scripts/check_source_health.py --url "$SOURCE_URL" --ca "$CA_CERT"` (atau smoke lokal `first_check.py --role source` bila `SOURCE_URL` kosong).
  2. **Ubah `Makefile`:** Tambahkan target `pipeline-source:` memanggil `bash scripts/pipeline_source.sh` (dan daftarkan di `.PHONY`).
  3. **Tambah tes statis di `tests/test_deployment_source.py`:** `test_pipeline_source_script_has_strict_mode_and_valid_bash_syntax`.
- **Uji Mandiri & Bukti Wajib:**
  - **Run Sukses:** Jalankan `VM_HOST=loglab@<IP_VM_A> SOURCE_URL=https://<IP_VM_A>:8443 CA_CERT=... make pipeline-source`, simpan log utuh.
  - **Run Gagal (Wajib Dibuktikan):** Buat sementara 1 assertion gagal di `tests/test_source.py` (jangan di-commit!), jalankan `make pipeline-source`, buktikan tahap `rsync` / `restart` **tidak pernah dieksekusi** (exit code bukan 0), lalu kembalikan tes ke kondisi lulus.

### Tugas Spesifik Arhasya (VM B — `LogLab-Monitor-Arhasya`)
- **Branch Git:** `feat/m11-arhasya-automation`
- **File yang wajib dibuat / diubah:**
  1. **Buat `scripts/pipeline_monitor.sh` (`chmod +x`):**
     - Wajib diawali `set -euo pipefail`.
     - Tahap 1 (*Quality & Model Gate*): jalankan `python3 scripts/check_contract.py`, `.venv/bin/python -m unittest discover -s tests -p "test_monitor*.py" -v`, `.venv/bin/python -m unittest discover -s tests -p "test_ml_pipeline.py" -v`, serta verifikasi checksum model `(cd models/baseline-v1 && sha256sum -c model.json.sha256)`.
     - Tahap 2 (*Deploy Opsional ke VM B*): jika `VM_HOST` diisi, `rsync -az --delete src/ "$VM_HOST:~/LogLab/src/"`, pastikan `/var/lib/loglab/model.json.sha256` valid di VM B, lalu `ssh "$VM_HOST" "sudo systemctl restart loglab-monitor"`.
     - Tahap 3 (*Smoke Test + Smoke Inference*): jika `MONITOR_URL`, `CA_CERT`, dan `SOURCE_ENV` (atau `TOKEN`) diisi, jalankan `scripts/check_monitor_health.py --url "$MONITOR_URL" --ca "$CA_CERT"` + `peer_sim source --scenario SC-01,SC-04`.
  2. **Ubah `Makefile`:** Tambahkan target `pipeline-monitor:` memanggil `bash scripts/pipeline_monitor.sh` (dan daftarkan di `.PHONY`).
  3. **Tambah tes statis di `tests/test_deployment.py`:** `test_pipeline_monitor_script_checks_model_sha256_and_uses_strict_mode`.
- **Uji Mandiri & Bukti Wajib:**
  - **Run Sukses** & **Run Gagal** (simulasikan dengan salinan `model.json` yang checksumnya salah sementara atau test gagal sementara — pastikan deploy berhenti sebelum menyentuh VM B).
  - Gabungkan ke `docs/artefak/LogLab_M11_Automation-Workflow.md` & `.pdf`.

---

## Modul 12 — System Security & Hardening

**Tujuan:** Mengaudit exposure jaringan, least privilege, izin berkas sensitif, dan proxy/header keamanan dengan bukti **Before-After** terukur.

![Diagram Alur Modul 12 Security Hardening](../architecture/assets/learning/m12-security-hardening.png)

[Sumber Mermaid](../architecture/assets/learning/m12-security-hardening.mmd).

### Tugas Spesifik Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `feat/m12-erna-hardening`
- **File yang wajib dibuat / diubah:**
  1. **Buat `scripts/audit_source_security.sh` (`chmod +x`):**
     Script audit non-destruktif (membutuhkan `sudo` di VM A) yang memeriksa 7 kontrol dan mencetak `[PASS]`/`[FAIL]` (tanpa mencetak isi secret!):
     1. `ss -lntup` hanya mengizinkan port `22` & `8443` (tidak ada SQLite/port tak dikenal).
     2. Proses `loglab.source_main:app` berjalan sebagai user `loglab-svc` (bukan `root`).
     3. Mode izin persis: `/etc/loglab` (`0750` `root:loglab-svc`), `/etc/loglab/source.env` (`0600` `root:root`), `/etc/loglab/tls.key` (`0640` `root:loglab-svc`), `/etc/loglab/test-accounts.json` (`0600` `root:root`), `/var/lib/loglab` (`0700` `loglab-svc:loglab-svc`).
     4. `/etc/loglab/ca.key` **tidak ada** di VM A.
     5. `runuser -u loglab-svc -- ls /home/loglab/.ssh` **ditolak**.
     6. `nft list ruleset` aktif dengan `policy drop` pada chain `input` & `forward`.
     7. Tidak ada file secret/DB ter-track di Git (`git ls-files | grep -E '\.(sqlite3|key|pem)$'` kosong).
  2. **Tambah tes sintaks di `tests/test_deployment_source.py`.**
- **Langkah Eksekusi Before-After di VM A:**
  - *Before:* Jalankan `sudo bash scripts/audit_source_security.sh` saat `LOGLAB_SKIP_FIREWALL=1` (catat temuan awal: firewall belum aktif).
  - *Hardening:* Aktifkan firewall dengan `LOGLAB_ALLOW_CIDR=<subnet-ssh-host-atau-vpn> sudo make setup-source` (atau `source.nft` bila host-only).
  - *After:* Jalankan ulang `sudo bash scripts/audit_source_security.sh` dan pastikan semua 7 kontrol `[PASS]`.

### Tugas Spesifik Arhasya (VM B — `LogLab-Monitor-Arhasya` + Nginx)
- **Branch Git:** `feat/m12-arhasya-hardening`
- **File yang wajib dibuat / diubah:**
  1. **Buat `scripts/audit_monitor_security.sh` (`chmod +x`):**
     Memeriksa 8 kontrol di VM B (dan Nginx di Laptop B bila dipakai):
     1. `ss -lntup` hanya port `22` & `8443`.
     2. Proses `loglab.monitor_main:app` berjalan sebagai `loglab-svc`.
     3. Mode izin persis: `/etc/loglab` (`0750`), `monitor.env` (`0600`), `tls.key` (`0640`), `/var/lib/loglab` (`0700`), `/var/backups/loglab` (`0700`), `model.json` & `model.json.sha256` (`0640` `loglab-svc:loglab-svc`).
     4. `/etc/loglab/ca.key` **tidak ada** di VM B.
     5. `runuser -u loglab-svc -- ls /home/loglab/.ssh` **ditolak**.
     6. `nft list ruleset` aktif dengan `policy drop` dan VM A tidak diizinkan ke port `22` VM B.
     7. `curl -sI --cacert /etc/loglab/ca.crt https://127.0.0.1:8443/login` mengembalikan header `Content-Security-Policy`, `Cache-Control: no-store`, dan `X-Content-Type-Options: nosniff`.
     8. Jika memakai Nginx `http` proxy (`loglab-monitor-https.conf.template`), pastikan `server_tokens off`, `client_max_body_size 16k`, dan `proxy_ssl_verify on` aktif.
  2. **Tambah tes sintaks di `tests/test_deployment.py` & cek header keamanan di `tests/test_console.py` (sudah ada atau lengkapi jika kurang).**
- **Artefak Tim (`LogLab_M12_Hardening-Checklist.xlsx`):**
  - Sheet 1 (`Baseline`), Sheet 2 (`Hardening`), Sheet 3 (`Verification`) berisi status Before -> Kontrol -> After untuk VM A dan VM B.

---

## Modul 13 — Failure Simulation & Recovery

**Tujuan:** Menguji kegagalan terkontrol pada service masing-masing tanpa merusak environment host, memverifikasi recovery otomatis/manual, serta menguji backup & restore SQLite kedua VM.

![Diagram Alur Modul 13 Failure Simulation dan Recovery](../architecture/assets/learning/m13-failure-recovery.png)

[Sumber Mermaid](../architecture/assets/learning/m13-failure-recovery.mmd).

### Tugas Spesifik Erna (VM A — Outage 60 Detik + Backup/Restore Source)
- **Branch Git:** `feat/m13-erna-recovery`
- **File yang wajib dibuat / diubah (menutup temuan M08 Source):**
  1. **Buat `deployment/source/loglab-source-backup.service` & `deployment/source/loglab-source-backup.timer`:**
     - Meniru persis `deployment/monitor/loglab-monitor-backup.*`: menjalankan `/home/loglab/LogLab/.venv/bin/python -m loglab.backup --source /var/lib/loglab/source.sqlite3 --destination /var/backups/loglab/source-daily.sqlite3` sebagai `User=loglab-svc`, `ReadWritePaths=/var/backups/loglab`, timer `OnCalendar=daily` + `Persistent=true`.
  2. **Buat `deployment/source/restore_drill.py`:**
     - Meniru `deployment/monitor/restore_drill.py` dengan fungsi `drill(backup: Path, live: Path | None) -> tuple[bool, list[str]]`:
       - Menyalin backup ke folder temp, menjalankan `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, `PRAGMA user_version`, menghitung baris pada tabel `auth_accounts`, `outbox` (total, `pending`, `acked`, `held`), `counters`, dan `meta`, membandingkan jumlah `accepted_local` vs `live` (jika diberikan), serta mencetak `HASIL: LULUS` / `HASIL: GAGAL`.
  3. **Ubah `deployment/source/loglab-source.service` & `deployment/source/setup.sh`:**
     - Pastikan direktori `/var/backups/loglab` dibuat (`0700` `loglab-svc:loglab-svc`), unit `loglab-source-backup.service` & `.timer` di-install dan diaktifkan (`systemctl enable --now loglab-source-backup.timer`) tanpa merusak assertion `tests/test_deployment_source.py`.
  4. **Tambah unit test di `tests/test_deployment_source.py`:**
     - Tambah `BackupUnitTests` dan `SourceRestoreDrillTests` (backup valid -> `LULUS`, backup korup/hilang -> `GAGAL`, file backup asli tidak berubah).
- **Simulasi Failure Mandiri via SSH di VM A:**
  - **F-S1 (Monitor Outage 60 Detik via `peer_sim`):**
    1. Pastikan `peer_sim monitor` aktif dan baseline sehat.
    2. Set mode `down_503` via `POST /_sim/fault`.
    3. Kirim 5 login (`demo-user-01`/`02`) ke Source; buktikan login tetap mengembalikan hasil auth normal dan `outbox` memiliki `5` baris `pending`.
    4. Tunggu 60 detik, kembalikan `peer_sim monitor` ke `normal`, ukur waktu sampai `pending == 0` dan `acked` bertambah 5, serta `/_sim/summary` mencatat tepat 5 event baru (0 hilang, 0 duplikat).
  - **F-S2 (Backup & Restore Drill Source):**
    ```bash
    sudo systemctl start loglab-source-backup.service
    sudo -u loglab-svc .venv/bin/python deployment/source/restore_drill.py \
      --backup /var/backups/loglab/source-daily.sqlite3 \
      --live /var/lib/loglab/source.sqlite3
    ```

### Tugas Spesifik Arhasya (VM B — Simulasi Model Failure + Restore Monitor)
- **Branch Git:** `feat/m13-arhasya-recovery`
- **File yang wajib dibuat / diubah:**
  1. **Ubah `src/loglab/model.py`:** Tambahkan entrypoint CLI ringan (`main(argv=None)`) mendukung `retry-failed --db <path> --model <model.json>` yang memuat paket dengan `load_model()`, memanggil `retry_failed(db_path, package.model_hash)`, lalu memanggil `infer_pending(...)` dan mencetak jumlah baris yang dipulihkan (aman dijalankan tanpa merusak test yang sudah ada).
  2. **Buat `scripts/drill_monitor_model_failure.sh`:** Script uji aman pada folder temp/env uji (atau DB uji terisolasi, bukan menghapus DB aktif sembarangan!) yang mendemonstrasikan siklus lengkap:
     - `model.json` valid -> `infer_pending` menghasilkan `state='succeeded'`.
     - `model.json` diubah 1 byte (`hash_mismatch`) -> `infer_pending` menghasilkan `state='failed'`, `label=None`, `reason='model_unavailable:hash_mismatch'`.
     - `model.json` dipulihkan -> `python -m loglab.model retry-failed ...` -> berubah menjadi `state='succeeded'`.
  3. **Tambah unit test di `tests/test_model.py`:** `test_cli_retry_failed_recovers_after_model_restored`.
- **Simulasi Failure Mandiri via SSH di VM B:**
  - **F-M1 (Simulasi Model Korup pada VM B):** Backup `/var/lib/loglab/model.json` ke `/var/backups/loglab/model.json.bak`, ganti sementara isi `/var/lib/loglab/model.json` dengan JSON valid namun hash berbeda, `sudo systemctl restart loglab-monitor`, kirim `SC-04` lewat `peer_sim source`, screenshot dashboard yang memperlihatkan `failed` (`hash_mismatch`)—bukan `normal`! Lalu kembalikan `model.json.bak`, restart service, jalankan `retry-failed`, verifikasi pulih.
  - **F-M2 (Backup & Restore Drill Monitor):**
    ```bash
    sudo systemctl start loglab-monitor-backup.service
    sudo -u loglab-svc .venv/bin/python deployment/monitor/restore_drill.py
    ```
- **Artefak Tim (`LogLab_M13_Recovery-Report.md` + `.pdf`):** Gabungkan F-S1, F-S2, F-M1, F-M2 (timeline menit/detik, evidence gagal, langkah pemulihan, MTTR, lesson learned).

---

## Modul 14 — SLI, SLO & Reliability

**Tujuan:** Mengubah data observasi menjadi SLI dan SLO terukur sesuai kapasitas VM praktikum (`1 vCPU / 1 GiB` untuk Source, `2 vCPU / 2 GiB` untuk Monitor).

![Diagram Alur Modul 14 SLI SLO dan Reliability](../architecture/assets/learning/m14-sli-slo.png)

[Sumber Mermaid](../architecture/assets/learning/m14-sli-slo.mmd).

### Tugas Spesifik Erna (VM A — SLI/SLO Source)
- **Branch Git:** `feat/m14-erna-sli-slo`
- **File yang wajib dibuat / diubah:**
  1. **Buat `scripts/measure_source_slo.py`:**
     - Argumen CLI: `--url`, `--ca`, `--username`, `--password-file` (baca password dari file privat, bukan flag CLI), `--count` (default `100`), `--rps` (default `5.0`), `--csv-out`, `--json-out`.
     - Melakukan request `POST /api/v1/login`, mencatat status HTTP & latency tiap request ke file CSV mentah (`index,http_status,latency_ms,ok`), lalu menghitung `success_rate`, `p50_ms`, `p95_ms`, `max_ms`.
  2. **Tambah unit test `tests/test_slo_scripts.py` (bagian Source):** Uji perhitungan persentil `p50`/`p95` dan penulisan CSV deterministik (pakai mock transport).
- **Target SLI/SLO Source yang Diukur:**
  - `SLI-S1` (*Login Availability* saat normal & saat `peer_sim monitor` mati `down_503`): `>= 99%`
  - `SLI-S2` (*Login API p95 Latency* pada `100 req @ 5 rps`): `<= 250 ms`
  - `SLI-S3` (*Backlog Recovery Time* untuk 50 event setelah `peer_sim` kembali normal): `<= 30 detik`
  - *Resource Guard:* Peak RSS `loglab-source` (`ps -o rss=`) `<= 256 MiB` (SRS `OP-04`).

### Tugas Spesifik Arhasya (VM B — SLI/SLO Monitor & ML)
- **Branch Git:** `feat/m14-arhasya-sli-slo`
- **File yang wajib dibuat / diubah:**
  1. **Buat `scripts/measure_monitor_slo.py`:**
     - Argumen CLI: `--monitor-url`, `--ca`, `--env-file` (atau `--token`), `--db` (opsional untuk mengukur waktu `seal -> commit` / jumlah snapshot), `--count` (default `300`), `--rps` (default `5.0`), `--csv-out`, `--json-out`.
     - Memanfaatkan `loglab.peer_sim.run_load_test(...)` dan mencatat hasil tiap run + RSS memori `loglab-monitor` ke CSV/JSON.
  2. **Tambah unit test di `tests/test_slo_scripts.py` (bagian Monitor):** Uji evaluasi `SLO passed/failed` terhadap ambang batas.
- **Target SLI/SLO Monitor yang Diukur:**
  - `SLI-M1` (*Ingest Success Rate* `POST /api/v1/events` pada `300 req @ 5 rps`): `>= 99%`
  - `SLI-M2` (*Ingest Receipt p95 Latency* lewat Nginx/HTTPS): `<= 1000 ms` (SRS `OP-04`)
  - `SLI-M3` (*Analysis + ML Inference Cycle p95*): `<= 5000 ms`, dengan Peak RSS `loglab-monitor <= 768 MiB` (SRS `OP-04`).
- **Artefak Tim (`LogLab_M14_Reliability-Evidence.xlsx`):**
  - Sheet 1 `SLI & SLO Definition` (rumus, sumber data, window uji)
  - Sheet 2 `Measurements` (data ringkasan + tempel referensi file CSV mentah)
  - Sheet 3 `Evaluation` (Lulus/Gagal + analisis gap antara aplikasi, jaringan Nginx/VM, DB, atau ML)
  - Sheet 4 `Improvement Plan` (minimal 1 perbaikan konkret per service).

---

## Modul 15 — Integrated Engineering System (Konsolidasi & Uji Nyata 2 VM)

**Tujuan:** Membekukan fitur (tidak menambah fitur baru), menggabungkan seluruh PR M09–M14 ke `staging` dan `production`, dan membuktikan komunikasi nyata **VM A Erna -> VM B Arhasya** pada commit yang sama.

![Diagram Alur Modul 15 Integrated Engineering System](../architecture/assets/learning/m15-integrated-system.png)

[Sumber Mermaid](../architecture/assets/learning/m15-integrated-system.mmd).

### Tugas Spesifik Erna (VM A — Source)
- **File yang wajib dibuat di akhir konsolidasi (PR terakhir ke `dev` sebelum freeze):**
  - Buat `deployment/source/evidence.py` (meniru `deployment/monitor/evidence.py`: menjalankan `test_source.py`, `test_sender.py`, `test_deployment_source.py`, `make check-contract`, `make test`, dan menyimpan log mentah di `~/loglab-evidence/erna-*.log`).
- **Langkah Eksekusi:**
  1. Pastikan semua PR M09–M14 Erna sudah masuk `dev`.
  2. Pada uji gabungan (baik lintas laptop via `dev-remote` + Nginx maupun final `vmware-host-only` di 1 host Windows 11): pasang commit `staging` yang sama persis dengan Arhasya.
  3. Jalankan `INT-01`, `INT-02`, dan `INT-03` ([panduan bersama](bersama.md#menyatukan-pekerjaan)): kirim skenario `SC-01`, `SC-02`, `SC-04`, dan `SC-07` (matikan Monitor 60 detik, pastikan nol event hilang/duplikat).

### Tugas Spesifik Arhasya (VM B — Monitor)
- **Langkah Eksekusi:**
  1. Pastikan semua PR M09–M14 Arhasya sudah masuk `dev` dan jalankan `deployment/monitor/evidence.py` pada commit integrasi.
  2. Jalankan `INT-04`, `INT-05`, dan `INT-06`: verifikasi seluruh skenario `SC-01`..`SC-06` (`READY`) dan `SC-08` (`OPEN`/`INCOMPLETE`) tampil di dashboard `/snapshots`, termasuk perbandingan `SC-06` (`Rules=normal` vs `ML=suspicious`).
  3. Verifikasi backup & restore drill akhir lulus, lalu bersama Erna setujui PR `staging -> production`.

### Titik Gabung Integrator (M15)
- Bekukan versi rilis: `git tag -a final-candidate -m "Final engineering system candidate" && git push origin final-candidate`.
- Susun `docs/artefak/LogLab_M15_Final-Engineering-System.md` & `.pdf` (Final Technical Documentation, tabel status acceptance `EP/AA/ML/UI/OP`, daftar known issues/future work, dan **Demo Plan 6–8 menit**).

---

## Modul 16 — Demonstration & Technical Defense

**Tujuan:** Mempresentasikan sistem berjalan pada 2 VM nyata (bukan localhost pengembang) dan mempertahankan keputusan teknis secara individu.

![Diagram Alur Modul 16 Demonstration dan Technical Defense](../architecture/assets/learning/m16-defense-submission.png)

[Sumber Mermaid](../architecture/assets/learning/m16-defense-submission.mmd).

### Pembagian Defense Individu (Wajib Dikuasai Tanpa Saling Menggantikan)

| Sesi Demo / Pertanyaan Penguji | Yang Didemokan & Dijelaskan **Erna (VM A — Source)** | Yang Didemokan & Dijelaskan **Arhasya (VM B — Monitor + Nginx + ML)** |
| --- | --- | --- |
| **1. Arsitektur & Kontrak** | Mengapa login (`SourceService._record`) langsung commit ke `outbox` SQLite sebelum menjawab user dan tidak boleh bergantung pada jaringan ke VM B (`EP-02`) | Mengapa `_store_event` wajib commit ke `monitor_events` sebelum mengirim `receipt` (`EP-03`/`EP-04`), dan bagaimana Nginx `stream`/HTTPS memisahkan akses eksternal |
| **2. Live Demo Alur Utama** | Membuka `https://<VM_A>:8443/login`, menjalankan `SC-01`, `SC-02`, `SC-04`, dan menunjukkan antrean `outbox` + watermark ACK kontigu | Membuka dashboard `https://<VM_B>:8443/`, menunjukkan hasil `SC-04`/`SC-05` dan perbedaan **`SC-06` (Rules=`normal` vs ML=`suspicious`)**, serta status `OPEN`/`INCOMPLETE` (`SC-08`) |
| **3. Trade-off Engineering** | Mengapa `LOGLAB_PSEUDONYM_KEY` (HMAC) hanya ada di VM A dan mengapa `uvicorn` Source wajib 1 worker dengan `sender.lock` | Mengapa model ML diekspor ke JSON numerik + SHA-256 (`model.json`) tanpa `scikit-learn`/`pickle` di VM, dan mengapa `MAX_CLOCK_OFFSET_MS = 2000` mencegah *false-normal* |
| **4. Bukti Security, Recovery & SLO** | Menunjukkan hasil **SC-07 outage 60 detik**, firewall `source.nft`, `audit_source_security.sh`, dan `deployment/source/restore_drill.py` | Menunjukkan hasil **model failure drill (`failed`, bukan normal)**, `deployment/monitor/restore_drill.py`, `audit_monitor_security.sh`, dan pengukuran `SLI/SLO` (`M14`) |

### Paket Pengumpulan Akhir (`LogLab_M16_Final-Submission`)
1. Pastikan tag final (`final-candidate` / `v1.1.0`) sama dengan kode yang dijalankan saat demo.
2. Buat `README-FINAL.pdf` merujuk tag rilis, daftar artefak lengkap **Modul 1 s.d. Modul 16** (Lampiran B), evidence demo aman (tanpa token, private key, atau password), serta ringkasan catatan defense masing-masing anggota.
