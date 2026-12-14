# Panduan Eksekusi Detail & Definisi Selesai: Modul 8 s.d. Modul 16 (VM A vs VM B)

<a href="../../README.md"><kbd>README</kbd></a> <a href="index.md"><kbd>Daftar Tugas Awal</kbd></a> <a href="erna.md"><kbd>Panduan Erna</kbd></a> <a href="arhasya.md"><kbd>Panduan Arhasya</kbd></a> <a href="../PENGEMBANGAN-TERDISTRIBUSI.md"><kbd>1 Laptop = 1 VM (SSH/Nginx)</kbd></a> <a href="../STUDY-CASE.md"><kbd>Study Case SC-01..08</kbd></a>

Dokumen ini adalah **playbook langkah demi langkah tanpa asumsi** untuk **Modul 8 sampai Modul 16**. Pekerjaan dipisah total menjadi dua jalur mandiri berdasarkan VM:

- **Erna — VM A (`LogLab-Source-Erna`, role `source`)**
- **Arhasya — VM B (`LogLab-Monitor-Arhasya`, role `monitor` + Nginx + ML Runtime)**
- **Integrator (`sedam-or`)** — Review PR, pembekuan tag Git (`baseline-v1`, `final-candidate`), dan kompilasi akhir tim (`LogLab_M08..M16`).

![Peta Pembagian Tugas Modul 8 sampai Modul 16](../architecture/assets/learning/modul-8-16-roadmap.png)

[Sumber Mermaid](../architecture/assets/learning/modul-8-16-roadmap.mmd).

---

## Daftar Isi Cepat

- [Pra-Kondisi Wajib Sebelum Modul 8 (Zero-Assumption Setup)](#pra-kondisi-wajib-sebelum-modul-8-zero-assumption-setup)
- [Definisi "Selesai" Global (Berlaku di Semua Modul)](#definisi-selesai-global-berlaku-di-semua-modul)
- [Daftar Artefak Tim Modul 8–16](#daftar-artefak-tim-modul-816)
- [Modul 8 — Engineering Baseline Review](#modul-8--engineering-baseline-review-baseline-v1--uts)
- [Modul 9 — System Deployment (`systemd` + `dev-remote` + Nginx)](#modul-9--system-deployment-systemd--dev-remote--nginx)
- [Modul 10 — Monitoring, Logging & Health Check](#modul-10--monitoring-logging--health-check)
- [Modul 11 — Automation Lokal](#modul-11--automation-lokal)
- [Modul 12 — System Security & Hardening](#modul-12--system-security--hardening)
- [Modul 13 — Failure Simulation & Recovery](#modul-13--failure-simulation--recovery)
- [Modul 14 — SLI, SLO & Reliability](#modul-14--sli-slo--reliability)
- [Modul 15 — Integrated Engineering System (Konsolidasi & Uji Nyata 2 VM)](#modul-15--integrated-engineering-system-konsolidasi--uji-nyata-2-vm)
- [Modul 16 — Demonstration & Technical Defense](#modul-16--demonstration--technical-defense)

---

## Pra-Kondisi Wajib Sebelum Modul 8 (Zero-Assumption Setup)

Agar tidak terjadi error path, port bentrok, atau izin ditolak di tengah praktikum, pastikan kondisi awal berikut terpenuhi **sebelum** menjalankan Modul 8:

### A. Pra-Kondisi VM A (Erna — Laptop Erna)
1. **OS & User VM:** Debian 13 (`trixie`), user non-root wajib bernama **`loglab`**, 1 vCPU / 1 GiB RAM.
2. **Lokasi Folder Kerja Wajib (`/home/loglab/LogLab`):**
   Skrip `deployment/source/setup.sh` dan unit `loglab-source.service` **mewajibkan** clone utama berada tepat di **`/home/loglab/LogLab`** (`~/LogLab`). Jangan menaruh clone kerja utama di `/opt`, `/root`, atau Desktop.
3. **Siapkan clone kerja & folder bukti privat di `[SSH VM A]`:**
   ```bash
   mkdir -p ~/loglab-evidence && chmod 0700 ~/loglab-evidence
   if [ ! -d ~/LogLab/.git ]; then
     git clone --branch dev https://github.com/sedam-or/Log-lab.git ~/LogLab
   fi
   cd ~/LogLab
   git fetch origin && git switch dev && git pull --ff-only
   make dev-setup
   ```
4. **Catat IP VM A yang bisa diakses Host Laptop Erna `[SSH VM A]`:**
   ```bash
   ip -4 -o addr show | awk '!/ lo / {print $2, $4}'
   ```
   Simpan IP tersebut sebagai `<IP_VM_A>` untuk catatan Modul 9–14 (contoh `192.168.x.x` atau `172.16.202.21`).
5. **Batas file yang boleh disentuh Erna:** `deployment/source/*`, `src/loglab/source_*`, `src/loglab/sender.py`, `scripts/*source*`, `tests/test_source.py`, `tests/test_sender.py`, `tests/test_deployment_source.py`, `tests/test_health_source.py`, `tests/test_slo_source.py`, `docs/tugas/erna.md`, serta bagian VM A pada `docs/artefak/*`. **Dilarang** mengubah `src/loglab/monitor_*`, `model.py`, `analysis.py`, `deployment/monitor/*`, `deployment/nginx/*`.

### B. Pra-Kondisi VM B (Arhasya — Laptop Arhasya)
1. **OS & User VM:** Debian 13 (`trixie`), user non-root wajib bernama **`loglab`**, 2 vCPU / 2 GiB RAM.
2. **Lokasi Folder Kerja Wajib (`/home/loglab/LogLab`):**
   Skrip `deployment/monitor/setup.sh` dan unit `loglab-monitor.service` **mewajibkan** clone utama berada tepat di **`/home/loglab/LogLab`** (`~/LogLab`).
3. **Siapkan clone kerja & folder bukti privat di `[SSH VM B]`:**
   ```bash
   mkdir -p ~/loglab-evidence && chmod 0700 ~/loglab-evidence
   if [ ! -d ~/LogLab/.git ]; then
     git clone --branch dev https://github.com/sedam-or/Log-lab.git ~/LogLab
   fi
   cd ~/LogLab
   git fetch origin && git switch dev && git pull --ff-only
   make dev-setup
   sha256sum -c models/baseline-v1/model.json.sha256
   ```
   Pastikan baris terakhir mencetak `model.json: OK`.
4. **Catat dua alamat jaringan di Laptop B:**
   - `<IP_VM_B>`: IP VM B yang bisa dijangkau oleh Host Laptop B (`ip -4 -o addr show | awk '!/ lo / {print $2, $4}'` di `[SSH VM B]`).
   - `<IP_HOST_B>`: IP LAN atau VPN (mis. Tailscale) **Host Laptop B** tempat Nginx mendengarkan `:8443`.
5. **Batas file yang boleh disentuh Arhasya:** `deployment/monitor/*`, `deployment/nginx/*`, `src/loglab/monitor_*`, `src/loglab/model.py`, `src/loglab/console.py`, `scripts/*monitor*`, `tests/test_monitor_app.py`, `tests/test_model.py`, `tests/test_console.py`, `tests/test_deployment.py`, `tests/test_health_monitor.py`, `tests/test_slo_monitor.py`, `docs/tugas/arhasya.md`, serta bagian VM B pada `docs/artefak/*`. **Dilarang** mengubah `src/loglab/source_*`, `src/loglab/sender.py`, `deployment/source/*`.

### C. Aturan Teknis Anti-Error (Wajib Dibaca Keduanya)
1. **Label Terminal:** Setiap blok perintah di dokumen ini diberi awalan eksplisit `[Host Laptop]`, `[SSH VM A]`, atau `[SSH VM B]`. Jangan menjalankan perintah `[Host Laptop]` di dalam VM, atau perintah `sudo systemctl` di dalam Host Laptop.
2. **`PrivateTmp=true` di systemd:** Unit `loglab-source.service` dan `loglab-monitor.service` memiliki `PrivateTmp=true` dan `ProtectHome=read-only`. **Jangan pernah** mengisi `LOGLAB_CA_BUNDLE`, `LOGLAB_TLS_CERT`, `LOGLAB_TLS_KEY`, `LOGLAB_DB_PATH`, atau `LOGLAB_MODEL_PATH` ke `/tmp/...`. Untuk CA simulator `peer_sim`, salin ke `/etc/loglab/peer-ca.crt` dengan izin `0644`.
3. **Izin file env & akun:** `/etc/loglab/source.env`, `/etc/loglab/monitor.env`, dan `/etc/loglab/test-accounts.json` berizin `0600` milik `root:root`. Gunakan `sudo` saat memanggil script yang membaca file-file tersebut, atau gunakan `--env-file` dari bundle uji sementara di `$HOME` (yang tetap harus berada **di luar** `~/LogLab`).
4. **Integritas `Makefile`:** Di Modul 11, Erna hanya boleh menambah blok `pipeline-source:` + `.PHONY`; Arhasya hanya boleh menambah blok `pipeline-monitor:` + `.PHONY`. Jangan mengubah target milik anggota lain.
5. **Aturan Workbook `.xlsx` Bersama (`M10`, `M12`, `M14` — Anti-Conflict Biner):** Kerangka resmi ketiga berkas biner ([LogLab_M10_Monitoring-Evidence.xlsx](../artefak/LogLab_M10_Monitoring-Evidence.xlsx), [LogLab_M12_Hardening-Checklist.xlsx](../artefak/LogLab_M12_Hardening-Checklist.xlsx), [LogLab_M14_Reliability-Evidence.xlsx](../artefak/LogLab_M14_Reliability-Evidence.xlsx)) sudah disediakan Integrator di `dev`. Karena `.xlsx` tidak bisa di-merge Git secara otomatis, **dilarang mengedit berkas `.xlsx` yang sama dari dua PR paralel**:
   - **Urutan baku M10, M12, dan M14:** **Arhasya** mengisi baris bagian Monitor terlebih dahulu -> PR ke `dev` -> di-merge.
   - Setelah PR Arhasya masuk `dev`, **Erna** menjalankan `git fetch origin && git switch dev && git pull --ff-only` (atau `git rebase origin/dev` di branch-nya), lalu **menambahkan baris Source** ke berkas `.xlsx` tersebut *(tanpa menimpa baris Arhasya)* sebelum membuka PR ke `dev`.
   - *(Jika suatu modul Erna selesai duluan, cukup dibalik atas izin Integrator di grup: yang belakangan wajib rebase ke `dev` setelah PR pertama di-merge.)*

---

## Definisi "Selesai" Global (Berlaku di Semua Modul)

Sebuah tugas modul untuk **Erna** atau **Arhasya** **TIDAK BOLEH** dinyatakan `Selesai` / `Lulus` sebelum **keenam syarat objektif berikut** terpenuhi seluruhnya:

1. **Artefak Kode & Branch Lengkap:** Seluruh file kode, skrip, dan unit test yang disyaratkan pada checklist modul tersebut ada di branch fitur milik masing-masing (berbasis `dev` terbaru), tidak menyentuh file milik peran lain di luar batas.
2. **Gate Otomatis Lulus Total (`0` Failure, `0` Error):**
   - `make check-contract` mencetak `PASS:` dengan exit code `0`.
   - `make test` lulus (`0` failed, `0` errors; tes opsional hanya boleh `skipped` jika binary OS seperti `nft` memang belum ada/tanpa netlink, bukan karena tes dimatikan).
3. **Verifikasi Nyata di VM Masing-Masing (Bukan Cuma Mock Lokal):** Seluruh perintah uji runtime pada langkah modul sudah dijalankan langsung di VM A (`loglab-source`) atau VM B (`loglab-monitor` + Nginx), menghasilkan output aktual sesuai kriteria lulus tiap modul, dan log mentahnya tersimpan di `~/loglab-evidence/mXX-*.log`.
4. **Kebersihan Keamanan Repo (`0` Secret Leak):** `git status` dan `git ls-files` tidak mengandung `*.env` privat (`source.env`, `monitor.env`), `*.sqlite3`, `*.key`, `*.pem`, `KREDENSIAL-PRIVAT.txt`, password mentah, atau token hex `64` karakter.
5. **Dokumentasi & Bukti Diperbarui Nyata:**
   - Tabel `## Catatan hasil` di `docs/tugas/erna.md` atau `docs/tugas/arhasya.md` diisi commit SHA aktual (`git rev-parse --short HEAD`), perintah yang benar-benar dijalankan, dan ringkasan output aktual (tanpa mengarang angka).
   - File artefak `docs/artefak/LogLab_MXX_*` untuk bagian peran masing-masing terisi sesuai template yang ditetapkan.
6. **PR Dibuka & Disetujui Reviewer (`dev`):** PR dari branch modul ke `dev` sudah dibuka dan semua check CI GitHub Actions berstatus `success`.

---

## Daftar Artefak Tim Modul 8–16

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

**Tujuan:** Membekukan baseline tanpa menambah fitur baru, membuktikan clone bersih di VM bisa dibangun ulang dari awal, dan menyusun backlog perbaikan terstruktur untuk Modul 9–14.

![Diagram Alur Modul 8 Baseline Review](../architecture/assets/learning/m08-baseline-review.png)

[Sumber Mermaid](../architecture/assets/learning/m08-baseline-review.mmd).

### A. Tugas Detail Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `docs/m08-erna-baseline-review` (dibuat dari `dev` terbaru di `~/LogLab`)
- **Prasyarat Masuk:** Pra-Kondisi VM A selesai; tidak ada perubahan kode fitur di modul ini.

#### Langkah-Langkah Spesifik Erna (M08)
1. **`[SSH VM A]` Uji clean-clone terisolasi dan simpan bukti log utuh:**
   ```bash
   rm -rf /tmp/LogLab-m08-check
   git clone --branch dev https://github.com/sedam-or/Log-lab.git /tmp/LogLab-m08-check
   cd /tmp/LogLab-m08-check
   {
     echo "=== COMMIT & ENV ==="
     git rev-parse HEAD
     python3 --version
     echo "=== DEV-SETUP ==="
     make dev-setup
     echo "=== CHECK-CONTRACT ==="
     make check-contract
     echo "=== FIRST-CHECK SOURCE ==="
     make first-check ROLE=source
     echo "=== FULL UNIT TEST ==="
     make test
   } 2>&1 | tee ~/loglab-evidence/m08-erna.log
   rm -rf /tmp/LogLab-m08-check
   ```
   **Hasil yang wajib terlihat di layar:** `PASS: contract 1.1.0...`, `PASS fondasi source`, dan ringkasan `Ran <N> tests ... OK` (atau `skipped=1` pada `test_syntax_accepted_by_nft_when_available` bila `nft` belum dijalankan sebagai root, `failures=0, errors=0`).
2. **`[SSH VM A]` Siapkan branch di clone kerja `~/LogLab`:**
   ```bash
   cd ~/LogLab
   git fetch origin && git switch dev && git pull --ff-only
   git switch -c docs/m08-erna-baseline-review
   ```
3. **`[SSH VM A]` Buat / lengkapi bagian VM A pada `docs/artefak/LogLab_M08_Baseline-Review.md`:**
   Pastikan memuat **semua** poin berikut (tanpa mengarang):
   - **Identitas Baseline:** commit SHA `dev` yang diuji + versi Python VM A + OS `Debian 13`.
   - **Tabel Traceability Source (`EP-01` s.d. `EP-07`):**
     | Req ID | Deskripsi Singkat | Berkas & Simbol Kode | File Tes Terkait | Status Baseline M08 |
     | --- | --- | --- | --- | --- |
     | `EP-01` | Login form & API JSON (`413`/`400`/`401`/`200`) | `src/loglab/source_app.py` (`create_app`) | `tests/test_source.py` | Implementasi ada; diuji lokal |
     | `EP-02` | Autentikasi lokal, HMAC pseudonim & atomik `outbox` | `src/loglab/source_service.py` (`SourceService.login`, `_record`) | `tests/test_source.py` | Implementasi ada; diuji lokal |
     | `EP-03` | Pengiriman event & penanganan `duplicate`/`conflict` | `src/loglab/sender.py` (`Sender.run_once`, `_deliver`) | `tests/test_sender.py` | Implementasi ada; diuji lokal |
     | `EP-04`/`EP-05` | Heartbeat status, backoff retry & watermark ACK | `src/loglab/sender.py` (`build_status`, `_schedule_retry`, `_ack`, `_hold`) | `tests/test_sender.py` | Implementasi ada; diuji lokal |
     | `EP-06`/`EP-07` | Seed akun demo, single-worker lock & DB wal/integrity | `src/loglab/seed_source_accounts.py`, `src/loglab/db.py` | `tests/test_source.py`, `tests/test_deployment_source.py` | Implementasi ada; belum diuji di systemd VM A |
   - **Daftar Temuan Backlog Source (wajib 3 item ini):**
     1. *(Major — Target M09)* `deployment/source/setup.sh` dan `loglab-source.service` belum dijalankan nyata pada guest Debian 13 + profil `dev-remote`.
     2. *(Major — Target M13)* `deployment/source/` belum memiliki unit backup harian (`loglab-source-backup.service`/`.timer`) dan skrip latihan restore (`deployment/source/restore_drill.py`).
     3. *(Minor — Target M10/M14/M15)* Belum ada health script terstruktur (`check_source_health.py`), SLO benchmark (`measure_source_slo.py`), dan skrip bukti (`deployment/source/evidence.py`).
4. **`[SSH VM A]` Perbarui tabel `## Catatan hasil` di `docs/tugas/erna.md`** dengan 1 baris per perintah (`make dev-setup`, `make check-contract`, `make first-check ROLE=source`, `make test`), mengisi **commit SHA aktual**, jumlah tes aktual dari `~/loglab-evidence/m08-erna.log`, dan status `Lulus`.
5. **`[SSH VM A]` Commit dan push branch:**
   ```bash
   cd ~/LogLab
   make check-contract
   git add docs/artefak/LogLab_M08_Baseline-Review.md docs/tugas/erna.md
   git commit -m "M08: catat hasil baseline review VM A Source (Erna)"
   git push -u origin docs/m08-erna-baseline-review
   ```

#### Definisi Selesai (DoD) Erna — Modul 8
Erna dinyatakan **SELESAI** di Modul 8 **hanya jika semua poin di bawah bernilai YA**:
- [ ] Log `~/loglab-evidence/m08-erna.log` tersimpan dan berasal dari clean-clone `/tmp/LogLab-m08-check` (`failures=0, errors=0`).
- [ ] `docs/artefak/LogLab_M08_Baseline-Review.md` berisi bagian **Baseline VM A Source** lengkap dengan commit SHA, tabel `EP-01..EP-07`, dan 3 temuan backlog M09–M14.
- [ ] `docs/tugas/erna.md` tabel `## Catatan hasil` sudah diisi baris hasil M08 dengan SHA & angka tes aktual (bukan teks placeholder `"Belum"`).
- [ ] PR `docs/m08-erna-baseline-review -> dev` terbuka dan seluruh CI GitHub Actions berstatus `success`.

---

### B. Tugas Detail Arhasya (VM B — `LogLab-Monitor-Arhasya`)
- **Branch Git:** `docs/m08-arhasya-baseline-review` (dibuat dari `dev` terbaru di `~/LogLab`)
- **Prasyarat Masuk:** Pra-Kondisi VM B selesai; paket `models/baseline-v1/` ada di `dev`.

#### Langkah-Langkah Spesifik Arhasya (M08)
1. **`[SSH VM B]` Uji clean-clone terisolasi + verifikasi paket ML + simpan log:**
   ```bash
   rm -rf /tmp/LogLab-m08-check
   git clone --branch dev https://github.com/sedam-or/Log-lab.git /tmp/LogLab-m08-check
   cd /tmp/LogLab-m08-check
   {
     echo "=== COMMIT & ENV ==="
     git rev-parse HEAD
     python3 --version
     echo "=== DEV-SETUP ==="
     make dev-setup
     echo "=== CHECK-CONTRACT ==="
     make check-contract
     echo "=== FIRST-CHECK MONITOR ==="
     make first-check ROLE=monitor
     echo "=== CHECKSUM MODEL ML ==="
     (cd models/baseline-v1 && sha256sum -c model.json.sha256)
     echo "=== ML PIPELINE TEST ==="
     .venv/bin/python -m unittest discover -s tests -p "test_ml_pipeline.py" -v
     echo "=== FULL UNIT TEST ==="
     make test
   } 2>&1 | tee ~/loglab-evidence/m08-arhasya.log
   rm -rf /tmp/LogLab-m08-check
   ```
   **Hasil yang wajib terlihat:** `model.json: OK`, semua tes di `test_ml_pipeline.py` `OK`, dan `make test` `failures=0, errors=0`.
2. **`[SSH VM B]` Buat branch kerja dari `dev`:**
   ```bash
   cd ~/LogLab
   git fetch origin && git switch dev && git pull --ff-only
   git switch -c docs/m08-arhasya-baseline-review
   ```
3. **`[SSH VM B]` Lengkapi bagian VM B pada `docs/artefak/LogLab_M08_Baseline-Review.md`** *(jika PR Erna belum masuk, tulis di bawah heading `## Baseline VM B Monitor & ML` agar mudah digabung saat merge)*:
   - **Identitas Baseline:** commit SHA `dev`, versi Python VM B, OS `Debian 13`, `model_version = lr-baseline-1.0.0`, dan hasil `sha256sum`.
   - **Tabel Traceability Monitor & ML (`AA-01..AA-05`, `ML-01..ML-06`, `UI-01..UI-05`):**
     | Req ID | Deskripsi Singkat | Berkas & Simbol Kode | File Tes Terkait | Status Baseline M08 |
     | --- | --- | --- | --- | --- |
     | `EP-03`/`EP-04` | Penerimaan event, idempotensi duplikat/konflik, source status | `src/loglab/monitor_app.py` (`_store_event`, `_store_status`) | `tests/test_monitor_app.py` | Implementasi ada; diuji lokal |
     | `AA-01`..`AA-05` | Segel window 60s, 7 fitur, quality gate `OPEN`/`STALE`/`INCOMPLETE`/`READY`, `rules-v1` | `src/loglab/features.py` (`compute_features`), `src/loglab/analysis.py` (`seal_due_snapshots`, `evaluate_quality`, `apply_rules`) | `tests/test_features.py`, `tests/test_analysis.py` | Implementasi ada; diuji lokal |
     | `ML-01`..`ML-06` | Loader SHA-256, inferensi `model.json`, fail-closed, pipeline F-05 | `src/loglab/model.py` (`load_model`, `predict`, `infer_pending`), `src/loglab/training.py` | `tests/test_model.py`, `tests/test_ml_pipeline.py` | Paket `lr-baseline-1.0.0` siap; belum diuji di VM B |
     | `UI-01`..`UI-05` | Console operator, sesi, CSRF, escaping, headers keamanan | `src/loglab/console.py` (`Console`, `register_console`) | `tests/test_console.py` | Implementasi ada; belum diuji via Nginx VM B |
   - **Daftar Temuan Backlog Monitor (wajib 3 item ini):**
     1. *(Major — Target M09)* `deployment/monitor/setup.sh`, pembacaan `/var/lib/loglab/model.json`, dan akses via Nginx `dev-remote` belum diverifikasi langsung di VM B Debian 13.
     2. *(Minor — Target M10)* `analysis_loop` pada `src/loglab/monitor_app.py` belum mencatat durasi milidetik (`duration_ms`, `sealed`, `rules`, `ml`) untuk observabilitas.
     3. *(Minor — Target M13/M14)* Belum ada CLI pemulihan `retry-failed` (`loglab.model`), skrip simulasi model korup (`drill_monitor_model_failure.sh`), dan skrip SLI/SLO (`measure_monitor_slo.py`).
4. **`[SSH VM B]` Perbarui tabel `## Catatan hasil` di `docs/tugas/arhasya.md`** (isi SHA aktual untuk baris `test_ml_pipeline.py`, `model.json.sha256`, `make check-contract`, `make test`).
5. **`[SSH VM B]` Commit & push branch `docs/m08-arhasya-baseline-review` ke GitHub lalu buka PR ke `dev`.**

#### Definisi Selesai (DoD) Arhasya — Modul 8
Arhasya dinyatakan **SELESAI** di Modul 8 **hanya jika semua poin di bawah bernilai YA**:
- [ ] Log `~/loglab-evidence/m08-arhasya.log` tersimpan dari clean-clone `/tmp/LogLab-m08-check` (`model.json: OK` + `failures=0, errors=0`).
- [ ] `docs/artefak/LogLab_M08_Baseline-Review.md` berisi bagian **Baseline VM B Monitor & ML** lengkap dengan tabel traceability & 3 temuan backlog.
- [ ] `docs/tugas/arhasya.md` tabel `## Catatan hasil` diperbarui dengan SHA aktual & hasil `test_ml_pipeline.py` + `sha256sum`.
- [ ] PR `docs/m08-arhasya-baseline-review -> dev` terbuka dan CI berstatus `success`.

### C. Titik Gabung & DoD Integrator (Modul 8)
- Integrator menggabungkan PR Erna & Arhasya ke `dev`, mengekspor `docs/artefak/LogLab_M08_Baseline-Review.pdf`, lalu membekukan tag:
  ```bash
  git switch dev && git pull --ff-only
  git tag -a baseline-v1 -m "UTS baseline v1"
  git push origin baseline-v1
  ```

---

## Modul 9 — System Deployment (`systemd` + `dev-remote` + Nginx)

**Tujuan:** Memasang Source di VM A dan Monitor + ML + Nginx di VM B sebagai service `systemd` permanen, membuktikan komunikasi HTTPS terverifikasi CA dari client luar, membuktikan bertahan setelah reboot, serta membuktikan rollback kode.

![Diagram Alur Modul 9 System Deployment dan Nginx](../architecture/assets/learning/m09-deployment-nginx.png)

[Sumber Mermaid](../architecture/assets/learning/m09-deployment-nginx.mmd).

### A. Tugas Detail Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `feat/m09-erna-source-deploy` (dari `dev` di `~/LogLab`)
- **Prasyarat Masuk:** M08 Erna selesai; VM A menyala dan `<IP_VM_A>` sudah diketahui.

#### Langkah-Langkah Spesifik Erna (M09)
1. **`[SSH VM A]` Cek IP aktif VM A dan siapkan branch:**
   ```bash
   cd ~/LogLab && git fetch origin && git switch dev && git pull --ff-only
   git switch -c feat/m09-erna-source-deploy
   hostname -I
   ```
   Pilih satu IPv4 VM A yang dapat di-ping dari Laptop Erna, sebut saja `<IP_VM_A>` (mis. IP host-only `172.16.202.21` atau IP adapter VMware lain).
2. **`[SSH VM A]` Buat bundle `dev-remote` khusus uji mandiri VM A (di luar folder repo Git):**
   Perhatikan: saat menguji Source **sendiri** memakai `peer_sim monitor`, arahkan `--monitor-url` ke `https://127.0.0.1:9443`. Sertakan `<IP_VM_A>` di `--source-san` agar browser/curl dari Laptop Erna percaya ke sertifikat VM A.
   ```bash
   rm -rf ~/loglab-bundle-erna
   python3 scripts/make_lab_bundle.py \
     --out ~/loglab-bundle-erna \
     --profile dev-remote \
     --monitor-url https://127.0.0.1:9443 \
     --source-san "IP:${IP_VM_A}"
   ```
   *(Ganti `${IP_VM_A}` dengan IP aktual VM A).* Pastikan keluar: `Bundle dibuat di /home/loglab/loglab-bundle-erna (... profile=dev-remote)`.
3. **`[SSH VM A]` Pasang `loglab-source.service` menggunakan skrip setup resmi:**
   ```bash
   rm -rf ~/bundle && mkdir -p ~/bundle
   cp ~/loglab-bundle-erna/ca.crt ~/bundle/
   cp -r ~/loglab-bundle-erna/source ~/bundle/
   sudo make setup-source LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1
   rm -rf ~/bundle
   ```
   **Cek wajib setelah langkah ini:** Output terakhir harus mencetak `==> SIAP: Source menjawab health.` dan `systemctl is-active loglab-source` harus mencetak `active`.
4. **`[SSH VM A — Terminal SSH ke-2]` Nyalakan `peer_sim monitor` dengan sertifikat Monitor dari bundle yang sama:**
   Dengan memakai `--cert ~/loglab-bundle-erna/monitor/tls.crt` dan `--key ~/loglab-bundle-erna/monitor/tls.key`, sertifikat simulator langsung sah diverifikasi oleh `/etc/loglab/ca.crt` yang sudah terpasang di VM A!
   ```bash
   cd ~/LogLab
   .venv/bin/python -m loglab.peer_sim monitor \
     --host 127.0.0.1 --port 9443 \
     --cert ~/loglab-bundle-erna/monitor/tls.crt \
     --key ~/loglab-bundle-erna/monitor/tls.key \
     --env-file ~/loglab-bundle-erna/source/source.env
   ```
   Biarkan terminal SSH ke-2 ini tetap berjalan (`Peer Monitor HTTPS siap di https://127.0.0.1:9443`).
5. **`[SSH VM A — Terminal SSH ke-1]` Ambil password `demo-user-01` untuk uji client:**
   ```bash
   cat ~/loglab-bundle-erna/KREDENSIAL-PRIVAT.txt
   ```
   *(Salin `ca.crt` ke Laptop Erna bila ingin uji dari Laptop Erna, mis. dengan `scp loglab@<IP_VM_A>:~/loglab-bundle-erna/ca.crt ~/Downloads/loglab-ca.crt`.)*
6. **`[Host Laptop Erna]` Uji akses HTTPS `/health` dan `/api/v1/login` dari client luar VM A:**
   ```bash
   curl --cacert ~/Downloads/loglab-ca.crt https://<IP_VM_A>:8443/health
   curl --cacert ~/Downloads/loglab-ca.crt -i -H 'Content-Type: application/json' \
     -d '{"username":"demo-user-01","password":"<PASSWORD_DEMO_01>"}' \
     https://<IP_VM_A>:8443/api/v1/login
   ```
   Uji juga 1x dari browser Laptop Erna ke `https://<IP_VM_A>:8443/login` (atau `curl -k` hanya jika belum import CA di browser, dan catat screenshot layar VMware VM A + browser).
   **Hasil wajib:** `/health` mengembalikan `{"service":"loglab-source","state":"ready","contract_version":"1.1.0"}` dan `/api/v1/login` mengembalikan HTTP `200` `{"result":"success"}`.
7. **`[SSH VM A — Terminal SSH ke-1]` Buktikan event sampai ke `peer_sim monitor` dan `outbox` berubah jadi `acked`:**
   ```bash
   curl -s --cacert ~/loglab-bundle-erna/ca.crt https://127.0.0.1:9443/_sim/summary
   sudo sqlite3 /var/lib/loglab/source.sqlite3 "SELECT state, COUNT(*) FROM outbox GROUP BY state;"
   ```
   *(Jika `sqlite3` CLI belum ada di VM, gunakan `.venv/bin/python -c "import sqlite3; db=sqlite3.connect('file:/var/lib/loglab/source.sqlite3?mode=ro', uri=True); print(db.execute('SELECT state, COUNT(*) FROM outbox GROUP BY state').fetchall())"` dengan `sudo`.)*
   **Hasil wajib:** `stored_count >= 1` pada `/_sim/summary`, dan `outbox` menunjukkan `('acked', >= 1)` dengan `pending = 0`. Simpan seluruh log output langkah 3–7 ke `~/loglab-evidence/m09-erna-deploy.log`.
8. **`[SSH VM A]` Uji idempotensi `setup.sh` dan ketahanan Reboot:**
   ```bash
   sudo make setup-source LOGLAB_SKIP_FIREWALL=1
   sudo reboot
   ```
   Tunggu 60 detik, masuk kembali lewat SSH ke VM A, lalu buktikan service tetap hidup:
   ```bash
   systemctl is-active loglab-source.service
   curl -fsS --cacert /etc/loglab/ca.crt https://127.0.0.1:8443/health
   ```
9. **`[SSH VM A]` Uji Rollback eksplisit (tanpa merusak branch kerja):**
   ```bash
   cd ~/LogLab
   git switch --detach baseline-v1
   sudo systemctl restart loglab-source.service
   systemctl is-active loglab-source.service
   curl -fsS --cacert /etc/loglab/ca.crt https://127.0.0.1:8443/health
   git switch feat/m09-erna-source-deploy
   sudo systemctl restart loglab-source.service
   curl -fsS --cacert /etc/loglab/ca.crt https://127.0.0.1:8443/health
   ```
   Simpan log rollback ke `~/loglab-evidence/m09-erna-rollback.log`.
10. **`[SSH VM A]` Tulis dokumentasi `docs/artefak/LogLab_M09_Deployment-Notes.md` (bagian `## Deployment VM A Source — Erna`):**
    Cantumkan tabel spesifikasi VM aktual (`hostname`, `<IP_VM_A>`, output `free -h`, `df -h`, versi Python/Debian), perintah setup & uji `peer_sim monitor`, output `/health` + `/_sim/summary`, hasil uji reboot, dan langkah rollback teruji. Perbarui `docs/tugas/erna.md` tabel `## Catatan hasil`, commit, push, dan buka PR ke `dev`. *(Jangan memodifikasi `deployment/source/setup.sh` kecuali ada bug nyata Debian 13 yang terdokumentasi di PR.)*

#### Definisi Selesai (DoD) Erna — Modul 9
Erna dinyatakan **SELESAI** di Modul 9 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `systemctl is-active loglab-source.service` bernilai `active` baik setelah `setup-source` ulang maupun setelah `sudo reboot` (dalam `<= 60 detik`).
- [ ] `https://<IP_VM_A>:8443/health` dapat diakses dari **Host Laptop Erna** dengan CA (`curl --cacert`) dan menjawab `state: "ready"`.
- [ ] Uji login via `/api/v1/login` dan `/login` menghasilkan event yang diterima `peer_sim monitor` (`stored_count >= 1`) dan `outbox` berstatus `acked` (`pending = 0`).
- [ ] Prosedur rollback (`baseline-v1 -> restart -> /health ready -> dev -> restart`) dijalankan nyata dan terekam di `~/loglab-evidence/m09-erna-rollback.log`.
- [ ] `docs/artefak/LogLab_M09_Deployment-Notes.md` (bagian VM A Source) dan `docs/tugas/erna.md` terisi hasil aktual, tanpa satu pun file secret/bundle masuk Git (`git status` bersih dari `.env`/`.key`/`.sqlite3`).
- [ ] `make check-contract` dan `make test` lulus, PR ke `dev` terbuka dan CI `success`.

---

### B. Tugas Detail Arhasya (VM B — `LogLab-Monitor-Arhasya` + Nginx + Model ML)
- **Branch Git:** `feat/m09-arhasya-monitor-deploy` (dari `dev` di `~/LogLab`)
- **Prasyarat Masuk:** M08 Arhasya selesai; VM B menyala; `<IP_VM_B>` (IP VM B yang dijangkau Host Laptop B) dan `<IP_HOST_B>` (IP LAN/VPN Host Laptop B) sudah dicatat.
- **Keputusan Mode Forwarder / Nginx (Tanpa Asumsi):** Arhasya **wajib memakai mode `stream` TLS Passthrough** ([loglab-monitor-stream.conf.template](../../deployment/nginx/loglab-monitor-stream.conf.template)) di Host Laptop B. Mode `http` reverse proxy ([loglab-monitor-https.conf.template](../../deployment/nginx/loglab-monitor-https.conf.template)) dipakai hanya jika Nginx host tidak memiliki modul `stream`.
  - **Deviasi Lingkungan Host Windows yang Diterima (`Smart App Control`):** Jika host Windows 11 memblokir biner `nginx.exe` karena *Smart App Control* (dan tidak memakai WSL2), Arhasya **diperbolehkan** mengganti Nginx `stream` dengan `netsh interface portproxy add v4tov4 listenaddress=0.0.0.0 listenport=8443 connectaddress=<IP_VM_B> connectport=8443` + aturan *Windows Defender Firewall* TCP `8443` yang dibatasi ke subnet/IP mitra uji. Deviasi ini tetap mempertahankan TLS *end-to-end*, verifikasi CA, token, dan header keamanan di Uvicorn VM B, **asal dicatat lengkap** di bagian *Deviasi Lingkungan* `LogLab_M09_Deployment-Notes.md` beserta perintah rollback (`netsh interface portproxy delete v4tov4 ...`).

#### Langkah-Langkah Spesifik Arhasya (M09)
1. **`[SSH VM B]` Siapkan branch dan buat bundle `dev-remote`:**
   ```bash
   cd ~/LogLab && git fetch origin && git switch dev && git pull --ff-only
   git switch -c feat/m09-arhasya-monitor-deploy
   ```
   Buat bundle di luar Git (ganti `<IP_HOST_B>` dan `<IP_VM_B>` dengan IP aktual):
   ```bash
   rm -rf ~/loglab-bundle-arhasya
   python3 scripts/make_lab_bundle.py \
     --out ~/loglab-bundle-arhasya \
     --profile dev-remote \
     --monitor-url "https://${IP_HOST_B}:8443" \
     --monitor-san "IP:${IP_HOST_B},IP:${IP_VM_B},DNS:loglab-monitor.internal"
   ```
2. **`[SSH VM B]` Pasang `loglab-monitor.service` + baseline model `lr-baseline-1.0.0`:**
   ```bash
   rm -rf ~/bundle && mkdir -p ~/bundle
   cp ~/loglab-bundle-arhasya/ca.crt ~/bundle/
   cp -r ~/loglab-bundle-arhasya/monitor ~/bundle/
   sudo make setup-monitor LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1
   rm -rf ~/bundle
   sudo ls -l /var/lib/loglab/model.json /var/lib/loglab/model.json.sha256
   sudo bash -c 'cd /var/lib/loglab && sha256sum -c model.json.sha256'
   ```
   **Hasil wajib:** `model.json: OK`, `systemctl is-active loglab-monitor` bernilai `active`, dan `systemctl is-active loglab-monitor-backup.timer` bernilai `active`.
3. **`[Host Laptop Arhasya]` Pasang dan aktifkan Nginx `stream` port forwarding `:8443`:**
   - Pastikan modul `stream` aktif di Nginx Host (`nginx -V 2>&1 | grep -E 'with-stream|stream'` — di Debian/Ubuntu pasang `sudo apt install nginx libnginx-mod-stream` jika perlu; di Windows/WSL gunakan Nginx Windows atau Ubuntu WSL2).
   - **Perhatian lokasi blok `stream {}`:** Blok `stream { ... }` **wajib** diletakkan di **top-level `/etc/nginx/nginx.conf`** (di luar blok `http { ... }`), **BUKAN** di `/etc/nginx/sites-enabled/` (meletakkan `stream` di dalam `sites-enabled/` akan menyebabkan error `nginx: [emerg] "stream" directive is not allowed here`).
   - Salin isi [loglab-monitor-stream.conf.template](../../deployment/nginx/loglab-monitor-stream.conf.template) ke bagian bawah `/etc/nginx/nginx.conf`, ganti `server 172.16.202.22:8443;` dengan `server <IP_VM_B>:8443;`, lalu uji:
     ```bash
     sudo nginx -t && sudo systemctl reload nginx
     scp loglab@<IP_VM_B>:~/loglab-bundle-arhasya/ca.crt ~/Downloads/loglab-ca.crt
     curl --cacert ~/Downloads/loglab-ca.crt https://<IP_HOST_B>:8443/health
     ```
   **Hasil wajib:** `nginx -t` mencetak `syntax is ok` / `test is successful`, dan `curl` ke IP Host Laptop B mengembalikan `{"service":"loglab-monitor","state":"ready","contract_version":"1.1.0"}`.
4. **`[SSH VM B]` Salin sementara `source.env` uji & kirim semua Study Case (`SC-01..SC-08`) melewati Nginx:**
   ```bash
   cd ~/LogLab
   .venv/bin/python -m loglab.peer_sim source \
     --monitor-url "https://${IP_HOST_B}:8443" \
     --ca ~/loglab-bundle-arhasya/ca.crt \
     --env-file ~/loglab-bundle-arhasya/source/source.env \
     --state-file ~/loglab-evidence/m09-peer-source-state.json \
     --scenario all | tee ~/loglab-evidence/m09-arhasya-replay.log
   ```
5. **`[Host Laptop Arhasya — Browser]` Verifikasi dashboard & perbandingan Rules vs ML:**
   - Tunggu **5 detik** setelah replay selesai agar `analysis_loop` menyelesaikan siklusnya.
   - Ambil username/password operator dari `[SSH VM B]`: `grep '^operator' ~/loglab-bundle-arhasya/KREDENSIAL-PRIVAT.txt`.
   - Buka browser ke `https://<IP_HOST_B>:8443/login`, login sebagai `operator`, buka `/snapshots`.
   - **Hasil wajib yang harus terlihat dan di-screenshot:**
     1. Status model di header/status: `loaded`, version `lr-baseline-1.0.0`.
     2. `SC-01`..`SC-03`: Quality `READY`, Rules `normal`, ML `normal`.
     3. `SC-04`..`SC-05`: Quality `READY`, Rules `suspicious`, ML `suspicious`.
     4. **`SC-06` (Gray Area):** Quality `READY`, **Rules `normal`**, **ML `suspicious`**.
     5. `SC-08`: Snapshot tetap `OPEN` (`ineligible`) dan tidak diberi label `normal`.
6. **`[SSH VM B]` Uji idempotensi `setup-monitor`, Reboot persistence, & Rollback:**
   ```bash
   sudo make setup-monitor LOGLAB_SKIP_FIREWALL=1
   sudo reboot
   ```
   Tunggu 60 detik, SSH kembali ke VM B, pastikan `systemctl is-active loglab-monitor` = `active` dan `/health` = `ready`.
   Lalu uji rollback Monitor + Model *(gunakan `baseline-v1` bila sudah tersedia, atau `d89e042` jika `baseline-v1` masih menunggu PR M08 anggota lain; jangan gunakan `baseline-m07` karena belum mendukung `dev-remote`)*:
   ```bash
   cd ~/LogLab
   git switch --detach d89e042   # atau baseline-v1 jika tag sudah dibuat
   sudo systemctl restart loglab-monitor.service
   curl -fsS --cacert /etc/loglab/ca.crt https://127.0.0.1:8443/health
   git switch feat/m09-arhasya-monitor-deploy
   sudo systemctl restart loglab-monitor.service
   ```
   Simpan log langkah 2–6 ke `~/loglab-evidence/m09-arhasya-deploy.log`.
7. **`[SSH VM B]` Lengkapi `docs/artefak/LogLab_M09_Deployment-Notes.md` (bagian `## Deployment VM B Monitor + Nginx — Arhasya`)** dan `docs/tugas/arhasya.md`, commit, push, dan buka PR ke `dev`.

#### Definisi Selesai (DoD) Arhasya — Modul 9
Arhasya dinyatakan **SELESAI** di Modul 9 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `systemctl is-active loglab-monitor.service` = `active` dan `loglab-monitor-backup.timer` = `active` setelah `setup-monitor` ulang dan setelah `sudo reboot`.
- [ ] `/var/lib/loglab/model.json` valid sesuai `/var/lib/loglab/model.json.sha256` (`model.json: OK`).
- [ ] Nginx host lulus `nginx -t`, dan `curl --cacert` ke `https://<IP_HOST_B>:8443/health` menjawab `state: "ready"`.
- [ ] Replay `peer_sim source --scenario all` melewati Nginx berhasil (exit code `0`) dan screenshot dashboard browser menunjukkan `lr-baseline-1.0.0`, `SC-01..SC-05`, perbedaan **`SC-06` (`Rules=normal` vs `ML=suspicious`)**, dan `SC-08` `OPEN`.
- [ ] Prosedur rollback kode + verifikasi ulang `/health` dan model terekam di log evidence.
- [ ] `docs/artefak/LogLab_M09_Deployment-Notes.md` (bagian VM B) & `docs/tugas/arhasya.md` terupdate, zero secret di Git, `make check-contract` & `make test` lulus, PR terbuka dengan CI `success`.

---

## Modul 10 — Monitoring, Logging & Health Check

**Tujuan:** Melengkapi Source & Monitor dengan skrip health check JSON berstandar, log terstruktur bebas secret (`loglab.sender` & `analysis_cycle`), serta mengumpulkan baseline metrik normal-state vs failure-state.

![Diagram Alur Modul 10 Monitoring dan Health Check](../architecture/assets/learning/m10-monitoring-health.png)

[Sumber Mermaid](../architecture/assets/learning/m10-monitoring-health.mmd).

### A. Tugas Detail Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `feat/m10-erna-observability` (dari `dev` di `~/LogLab`)
- **Prasyarat Masuk:** M09 Erna terpasang dan service aktif.

#### Langkah-Langkah Spesifik Erna (M10)
1. **`[SSH VM A]` Buat branch kerja:**
   ```bash
   cd ~/LogLab && git fetch origin && git switch dev && git pull --ff-only
   git switch -c feat/m10-erna-observability
   ```
2. **`[SSH VM A]` Tambahkan structured logging ke `src/loglab/sender.py`:**
   Buka `src/loglab/sender.py`:
   - Pastikan ada `import logging` di bagian atas dan `log = logging.getLogger("loglab.sender")` pada module level.
   - Di dalam `Sender._ack(self, event_id: str, receipt_status: str)` setelah `db.execute(...)`, tambahkan:
     ```python
     log.info("outbox_acked event_id=%s receipt=%s", event_id, receipt_status)
     ```
   - Di dalam `Sender._schedule_retry(self, event_id: str, attempts: int, reason: str)` setelah `db.execute(...)`, tambahkan:
     ```python
     log.warning("outbox_retry event_id=%s attempt=%d reason=%s", event_id, attempts, reason)
     ```
   - Di dalam `Sender._hold(self, event_id: str, attempts: int, reason: str)` setelah `db.execute(...)`, tambahkan:
     ```python
     log.error("outbox_held event_id=%s attempt=%d reason=%s", event_id, attempts + 1, reason)
     ```
   - **Larangan keras:** Dilarang mencetak `self.settings.source_token`, `payload_json`, `account_token`, `client_token`, username, atau password di pesan log mana pun.
3. **`[SSH VM A]` Buat `scripts/check_source_health.py` dengan spesifikasi persis ini:**
   - **Argumen CLI (`argparse`):**
     - `--url` (default `https://127.0.0.1:8443`)
     - `--ca` (default `/etc/loglab/ca.crt`)
     - `--db` (opsional `Path`, default `None`)
     - `--timeout` (`float`, default `3.0`)
   - **Logika:**
     - Gunakan `httpx.get(f"{url.rstrip('/')}/health", verify=str(ca), timeout=timeout)` dengan `t0 = time.monotonic()`. Hitung `health_latency_ms = round((time.monotonic() - t0) * 1000, 2)`.
     - Jika `--db` diberikan dan `db.is_file()`, buka SQLite mode read-only (`sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)`), lalu baca:
       - `SELECT state, COUNT(*) FROM outbox GROUP BY state` -> petakan ke `{"pending": int, "acked": int, "held": int}` (default `0` bila state belum ada).
       - `SELECT key, value FROM counters` -> petakan ke dict `{key: int(value)}`.
       - **Dilarang** meng-kueri tabel `auth_accounts` atau kolom `payload_json`.
   - **Output JSON ke `stdout` (1 JSON object):**
     ```json
     {
       "timestamp": "<UTC ISO-8601 Z>",
       "component": "loglab-source",
       "reachable": true,
       "http_status": 200,
       "state": "ready",
       "health_latency_ms": 12.34,
       "outbox": {"pending": 0, "acked": 5, "held": 0},
       "counters": {"offered": 5, "accepted_local": 5, "enqueue_rejected": 0, "request_rejected": 0}
     }
     ```
     *(Saat error jaringan/HTTP, `reachable` bernilai `false`, `http_status` `null` atau kode HTTP, `state` `null`, dan tetap cetak JSON valid ke stdout sebelum keluar.)*
   - **Exit code:** `0` **hanya jika** `reachable is True` dan `state == "ready"`; selain itu wajib exit code `1`.
4. **`[SSH VM A]` Tambahkan unit test:**
   - Di `tests/test_sender.py`, tambah test `test_sender_logs_are_structured_and_contain_no_secrets`: pakai `with self.assertLogs("loglab.sender", level="INFO")`, uji `503` (muncul `outbox_retry`), `422` (muncul `outbox_held`), dan `200` (muncul `outbox_acked`), lalu pastikan `settings.source_token` dan username tidak muncul di `"\n".join(cm.output)`.
   - Buat `tests/test_health_source.py`: uji fungsi helper `check_source_health.py` untuk skenario HTTP 200 + `state == "ready"` -> exit `0`, DB `outbox` & `counters` terbaca akurat, serta skenario koneksi gagal -> exit `1` dan `reachable is False`.
   - Jalankan tes lokal:
     ```bash
     make check-contract
     .venv/bin/python -m unittest tests/test_sender.py tests/test_health_source.py -v
     make test
     ```
5. **`[SSH VM A]` Uji nyata di VM A (Normal-State vs Failure-State + Fault Log):**
   ```bash
   # Normal-state:
   sudo .venv/bin/python scripts/check_source_health.py \
     --url https://127.0.0.1:8443 --ca /etc/loglab/ca.crt \
     --db /var/lib/loglab/source.sqlite3 | tee ~/loglab-evidence/m10-erna-normal.json

   # Failure-state (matikan sementara Source):
   sudo systemctl stop loglab-source.service
   sudo .venv/bin/python scripts/check_source_health.py \
     --url https://127.0.0.1:8443 --ca /etc/loglab/ca.crt ; echo "EXIT=$?"
   sudo systemctl start loglab-source.service
   ```
   Pastikan baris `EXIT=1` dan `"reachable": false` tercatat saat service berhenti!
   Lalu nyalakan `peer_sim monitor` (`Terminal SSH ke-2`), ubah mode ke `down_503`, kirim 1 login gagal/sukses ke `https://127.0.0.1:8443/api/v1/login`, catat log retry di `journalctl`, lalu kembalikan ke `normal`:
   ```bash
   curl -s --cacert ~/loglab-bundle-erna/ca.crt -H "Authorization: Bearer <TOKEN>" \
     -H 'Content-Type: application/json' -d '{"mode":"down_503"}' https://127.0.0.1:9443/_sim/fault
   curl -s --cacert ~/loglab-bundle-erna/ca.crt -H 'Content-Type: application/json' \
     -d '{"username":"demo-user-01","password":"<PASSWORD_DEMO_01>"}' https://127.0.0.1:8443/api/v1/login
   sleep 3
   sudo journalctl -u loglab-source.service -n 25 --no-pager | tee ~/loglab-evidence/m10-erna-journal.log
   curl -s --cacert ~/loglab-bundle-erna/ca.crt -H "Authorization: Bearer <TOKEN>" \
     -H 'Content-Type: application/json' -d '{"mode":"normal"}' https://127.0.0.1:9443/_sim/fault
   sleep 5
   sudo journalctl -u loglab-source.service -n 25 --no-pager | tee -a ~/loglab-evidence/m10-erna-journal.log
   ```
   Catat juga pemakaian resource VM A (`free -h`, `df -h /var/lib/loglab`, `ps -o pid,rss,vsz,comm -u loglab-svc`) ke `~/loglab-evidence/m10-erna-metrics.txt`.
6. **`[SSH VM A]` Siapkan data VM A untuk `docs/artefak/LogLab_M10_Monitoring-Evidence.xlsx`** (Sheet 1–4 baris Source), perbarui `docs/tugas/erna.md`, commit, push, dan buka PR ke `dev`.

#### Definisi Selesai (DoD) Erna — Modul 10
Erna dinyatakan **SELESAI** di Modul 10 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `src/loglab/sender.py` mencatat `outbox_acked`, `outbox_retry`, dan `outbox_held` pada logger `"loglab.sender"` tanpa pernah mencatat token/payload/username.
- [ ] `scripts/check_source_health.py` mengembalikan JSON sesuai skema dan exit code `0` (ready) vs `1` (down).
- [ ] Unit test `test_sender_logs_are_structured_and_contain_no_secrets` dan `tests/test_health_source.py` ada dan seluruh `make test` lulus (`0` fail).
- [ ] Bukti nyata VM A menunjukkan `check_source_health.py` exit `0` saat aktif, exit `1` saat stop, serta `journalctl -u loglab-source` memperlihatkan `outbox_retry` lalu `outbox_acked` saat `peer_sim` di-toggle `down_503` -> `normal`.
- [ ] Data sheet 1–4 VM A di `LogLab_M10_Monitoring-Evidence.xlsx` terisi lengkap dengan angka aktual RSS/disk/latency, `erna.md` terupdate, PR ke `dev` terbuka dan CI `success`.

---

### B. Tugas Detail Arhasya (VM B — `LogLab-Monitor-Arhasya`)
- **Branch Git:** `feat/m10-arhasya-observability` (dari `dev` di `~/LogLab`)
- **Prasyarat Masuk:** M09 Arhasya terpasang dan model baseline aktif di VM B.

#### Langkah-Langkah Spesifik Arhasya (M10)
1. **`[SSH VM B]` Siapkan branch:**
   ```bash
   cd ~/LogLab && git fetch origin && git switch dev && git pull --ff-only
   git switch -c feat/m10-arhasya-observability
   ```
2. **`[SSH VM B]` Tambahkan timing & structured log di `src/loglab/monitor_app.py`:**
   Di dalam `create_app` -> `analysis_loop()`:
   ```python
   t0 = time.monotonic()
   res = await run_in_threadpool(run_cycle, db_path, now, model, model_error)
   duration_ms = round((time.monotonic() - t0) * 1000, 2)
   if res["sealed"] + res["rules"] + res["ml"] > 0:
       log.info(
           "analysis_cycle duration_ms=%.2f sealed=%d rules=%d ml=%d",
           duration_ms,
           res["sealed"],
           res["rules"],
           res["ml"],
       )
   ```
   *(Fungsi `run_cycle` di `src/loglab/analysis.py` sudah mengembalikan dict persis dengan key `"sealed"`, `"rules"`, `"ml"`.)*
3. **`[SSH VM B]` Buat `scripts/check_monitor_health.py` dengan spesifikasi persis ini:**
   - **Argumen CLI:** `--url` (default `https://127.0.0.1:8443`), `--ca` (default `/etc/loglab/ca.crt`), `--db` (opsional `Path`), `--timeout` (`float`, default `3.0`).
   - **Kueri SQLite Read-Only (bila `--db` ada):**
     - Total event: `SELECT COUNT(*) FROM monitor_events`
     - Ringkasan snapshot: `SELECT quality, COUNT(*) FROM snapshots GROUP BY quality`
     - Ringkasan analisis: `SELECT result_kind, state, COUNT(*) FROM analysis_results GROUP BY result_kind, state`
     - Clock offset terakhir: `SELECT source_id, clock_offset_ms, received_at FROM source_status ORDER BY received_at DESC LIMIT 5`
     - **Dilarang keras** membaca tabel `sessions` atau `operators`.
   - **Output JSON:**
     `{"timestamp", "component": "loglab-monitor", "reachable": bool, "http_status": int|null, "state": str|null, "health_latency_ms": float, "events_total": int|null, "snapshots_by_quality": dict|null, "analysis_by_kind_state": dict|null, "source_status": list|null}`.
   - **Exit code:** `0` jika `reachable is True` dan `state == "ready"`, selain itu `1`.
4. **`[SSH VM B]` Tambah unit test:**
   - Di `tests/test_monitor_app.py`, tambah test yang memverifikasi `analysis_cycle duration_ms=` tercatat pada logger `"loglab.monitor"` saat `run_cycle` memproses snapshot/analisis (`sealed+rules+ml > 0`), dan tetap diam saat idle (`0`).
   - Buat `tests/test_health_monitor.py`: uji `check_monitor_health.py` untuk normal `200 ready -> exit 0`, membaca DB monitor tanpa menyentuh `sessions`/`operators`, dan `down -> exit 1`.
   - Jalankan `make check-contract` dan `make test`.
5. **`[SSH VM B]` Restart `loglab-monitor` dan uji Normal-State vs Failure-State + `analysis_cycle`:**
   ```bash
   sudo systemctl restart loglab-monitor.service
   # Normal-state langsung ke VM B dan melalui Nginx Laptop B:
   sudo .venv/bin/python scripts/check_monitor_health.py \
     --url https://127.0.0.1:8443 --ca /etc/loglab/ca.crt \
     --db /var/lib/loglab/monitor.sqlite3 | tee ~/loglab-evidence/m10-arhasya-normal.json

   # Failure-state:
   sudo systemctl stop loglab-monitor.service
   sudo .venv/bin/python scripts/check_monitor_health.py \
     --url https://127.0.0.1:8443 --ca /etc/loglab/ca.crt ; echo "EXIT=$?"
   sudo systemctl start loglab-monitor.service

   # Kirim event agar analysis_loop aktif & tercatat lognya:
   .venv/bin/python -m loglab.peer_sim source \
     --monitor-url "https://${IP_HOST_B}:8443" \
     --ca ~/loglab-bundle-arhasya/ca.crt \
     --env-file ~/loglab-bundle-arhasya/source/source.env \
     --state-file ~/loglab-evidence/m10-peer-source-state.json \
     --scenario SC-01,SC-04,SC-05,SC-06
   sleep 6
   sudo journalctl -u loglab-monitor.service -n 25 --no-pager | tee ~/loglab-evidence/m10-arhasya-journal.log
   free -h && df -h /var/lib/loglab && ps -o pid,rss,vsz,comm -u loglab-svc | tee ~/loglab-evidence/m10-arhasya-metrics.txt
   ```
6. **`[SSH VM B]` Lengkapi `docs/artefak/LogLab_M10_Monitoring-Evidence.xlsx` (Sheet 1–4 baris Monitor + Nginx)**, perbarui `docs/tugas/arhasya.md`, commit, push, dan buka PR ke `dev`.

#### Definisi Selesai (DoD) Arhasya — Modul 10
Arhasya dinyatakan **SELESAI** di Modul 10 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `src/loglab/monitor_app.py` mencatat `analysis_cycle duration_ms=... sealed=... rules=... ml=...` hanya saat ada pekerjaan (`sealed+rules+ml > 0`).
- [ ] `scripts/check_monitor_health.py` berfungsi dengan output JSON & exit code `0`/`1`, tanpa menyentuh `sessions`/`operators`.
- [ ] Test baru di `tests/test_monitor_app.py` + `tests/test_health_monitor.py` dan seluruh `make test` lulus (`0` fail).
- [ ] Di VM B nyata: normal-state exit `0`, failure-state (`stop`) exit `1`, log `journalctl` memuat minimal 1 baris `analysis_cycle duration_ms=...`, dan metrik RSS/disk tercatat.
- [ ] Workbook `docs/artefak/LogLab_M10_Monitoring-Evidence.xlsx` gabungan Erna + Arhasya lengkap 4 sheet, `arhasya.md` terupdate, PR terbuka dan CI `success`.

---

## Modul 11 — Automation Lokal

**Tujuan:** Membuat 1 perintah pipeline lokal terotomasi (`Quality Gate -> Deploy ke VM -> Smoke Test`) yang **berhenti seketika (*fail-fast*)** jika ada test gagal atau checksum model tidak valid, sehingga kode rusak tidak pernah masuk ke service VM aktif.

![Diagram Alur Modul 11 Automation Pipeline Lokal](../architecture/assets/learning/m11-automation-pipeline.png)

[Sumber Mermaid](../architecture/assets/learning/m11-automation-pipeline.mmd).

### A. Tugas Detail Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `feat/m11-erna-automation` (dari `dev` terbaru setelah M10 masuk `dev`)

#### Langkah-Langkah Spesifik Erna (M11)
1. **`[SSH VM A]` Buat branch dan tulis `scripts/pipeline_source.sh` (`chmod +x`):**
   Script **wajib** memiliki struktur eksak berikut:
   - Baris 1–2: `#!/usr/bin/env bash` dan `set -euo pipefail`.
   - **Tahap 1 (Quality Gate Lokal — wajib selalu jalan):**
     1. `python3 scripts/check_contract.py`
     2. `.venv/bin/python -m unittest discover -s tests -p "test_source.py" -v`
     3. `.venv/bin/python -m unittest discover -s tests -p "test_sender.py" -v`
     4. `.venv/bin/python -m unittest discover -s tests -p "test_health_source.py" -v`
     5. `bash -n deployment/source/setup.sh`
   - **Tahap 2 (Deploy ke VM A — jalan hanya bila `VM_HOST` tidak kosong):**
     ```bash
     if [ -n "${VM_HOST:-}" ]; then
       rsync -az --delete src/ "${VM_HOST}:~/LogLab/src/"
       ssh "${VM_HOST}" "sudo systemctl restart loglab-source.service"
     fi
     ```
   - **Tahap 3 (Smoke Test):**
     - Jika `SOURCE_URL` dan `CA_CERT` tidak kosong: `.venv/bin/python scripts/check_source_health.py --url "${SOURCE_URL}" --ca "${CA_CERT}"`
     - Jika kosong: `.venv/bin/python scripts/first_check.py --role source`
2. **`[SSH VM A]` Edit `Makefile`:**
   - Tambahkan `pipeline-source` ke daftar `.PHONY` baris 7.
   - Di bagian paling bawah `Makefile`, tambahkan:
     ```makefile
     pipeline-source:
     	bash scripts/pipeline_source.sh
     ```
   *(Jangan ubah baris `peer-*`, `dev-sync`, atau target Monitor.)*
3. **`[SSH VM A]` Tambah tes statis di `tests/test_deployment_source.py`:**
   Tambahkan test `test_pipeline_source_script_has_strict_mode_and_valid_bash_syntax` yang memastikan `scripts/pipeline_source.sh` ada, memuat `set -euo pipefail`, memanggil `check_contract.py`, `test_source.py`, `test_sender.py`, `check_source_health.py`, dan lolos `bash -n`.
4. **`[Host Laptop Erna atau SSH VM A]` Jalankan 2 wajib bukti: Run Sukses & Run Gagal (*Fail-Fast*):**
   - **Run Sukses:**
     *(Jika dijalankan dari Laptop Erna dengan venv terpasang, set `VM_HOST=loglab@<IP_VM_A>`; jika dijalankan langsung di dalam SSH VM A tanpa SSH loopback, set `SOURCE_URL=https://127.0.0.1:8443 CA_CERT=/etc/loglab/ca.crt make pipeline-source` atau aktifkan key SSH localhost.)*
     ```bash
     VM_HOST="loglab@${IP_VM_A}" \
     SOURCE_URL="https://${IP_VM_A}:8443" \
     CA_CERT="$HOME/Downloads/loglab-ca.crt" \
     make pipeline-source 2>&1 | tee ~/loglab-evidence/m11-erna-success.log
     ```
   - **Run Gagal (Simulasi Terkontrol — DILARANG di-commit):**
     1. Tambahkan sementara `self.fail("simulasi fail-fast M11")` di salah satu method `tests/test_source.py`.
     2. Jalankan perintah `make pipeline-source` yang sama persis (`| tee ~/loglab-evidence/m11-erna-fail.log ; echo "EXIT=$?"`).
     3. Buktikan di log bahwa pipeline **berhenti di Tahap 1** (`EXIT=1`) dan pesan deploy `rsync` / `systemctl restart` **sama sekali tidak muncul**.
     4. Kembalikan `tests/test_source.py` ke kondisi bersih (`git checkout -- tests/test_source.py`) dan verifikasi `git diff tests/test_source.py` kosong!
5. **`[SSH VM A]` Isi bagian VM A di `docs/artefak/LogLab_M11_Automation-Workflow.md` & perbarui `docs/tugas/erna.md`**, jalankan `make check-contract` & `make test`, commit, push, dan buka PR ke `dev`.

#### Definisi Selesai (DoD) Erna — Modul 11
Erna dinyatakan **SELESAI** di Modul 11 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `scripts/pipeline_source.sh` memiliki izin executable (`0755`), `set -euo pipefail`, serta `make pipeline-source` terdaftar di `Makefile`.
- [ ] `test_pipeline_source_script_has_strict_mode_and_valid_bash_syntax` dan seluruh `make test` lulus (`0` fail).
- [ ] Ada **dua log bukti aktual**: `m11-erna-success.log` (semua tahap lulus sampai `/health` ready) dan `m11-erna-fail.log` (berhenti di Quality Gate sebelum `rsync`/`restart`).
- [ ] Simulasi kegagalan pada `tests/test_source.py` sudah dikembalikan bersih (`git status` bersih).
- [ ] Bagian Source `docs/artefak/LogLab_M11_Automation-Workflow.md` + `docs/tugas/erna.md` terupdate, PR ke `dev` terbuka dan CI `success`.

---

### B. Tugas Detail Arhasya (VM B — `LogLab-Monitor-Arhasya`)
- **Branch Git:** `feat/m11-arhasya-automation` (dari `dev` terbaru setelah M10 masuk `dev`)

#### Langkah-Langkah Spesifik Arhasya (M11)
1. **`[SSH VM B]` Buat branch dan tulis `scripts/pipeline_monitor.sh` (`chmod +x`):**
   - Baris 1–2: `#!/usr/bin/env bash` dan `set -euo pipefail`.
   - **Tahap 1 (Quality & Model Checksum Gate):**
     1. `python3 scripts/check_contract.py`
     2. `(cd models/baseline-v1 && sha256sum -c model.json.sha256)`
     3. `.venv/bin/python -m unittest discover -s tests -p "test_monitor*.py" -v`
     4. `.venv/bin/python -m unittest discover -s tests -p "test_ml_pipeline.py" -v`
     5. `.venv/bin/python -m unittest discover -s tests -p "test_health_monitor.py" -v`
   - **Tahap 2 (Deploy ke VM B — bila `VM_HOST` diisi):**
     ```bash
     if [ -n "${VM_HOST:-}" ]; then
       rsync -az --delete src/ "${VM_HOST}:~/LogLab/src/"
       ssh "${VM_HOST}" "sudo bash -c 'cd /var/lib/loglab && sha256sum -c model.json.sha256' && sudo systemctl restart loglab-monitor.service"
     fi
     ```
   - **Tahap 3 (Smoke Test + Smoke Inference):**
     - Bila `MONITOR_URL` dan `CA_CERT` diisi: jalankan `.venv/bin/python scripts/check_monitor_health.py --url "${MONITOR_URL}" --ca "${CA_CERT}"`.
     - Bila `SOURCE_ENV` atau `TOKEN` ikut diisi: jalankan juga `.venv/bin/python -m loglab.peer_sim source --monitor-url "${MONITOR_URL}" --ca "${CA_CERT}" ${SOURCE_ENV:+--env-file "${SOURCE_ENV}"} ${TOKEN:+--token "${TOKEN}"} --scenario SC-01,SC-04`.
     - Jika `MONITOR_URL` kosong: jalankan `.venv/bin/python scripts/first_check.py --role monitor`.
2. **`[SSH VM B]` Edit `Makefile`:** Tambahkan `pipeline-monitor` ke `.PHONY` dan target `pipeline-monitor:` memanggil `bash scripts/pipeline_monitor.sh`.
3. **`[SSH VM B]` Tambah tes statis di `tests/test_deployment.py`:** `test_pipeline_monitor_script_checks_model_sha256_and_uses_strict_mode`.
4. **`[Host Laptop Arhasya / SSH VM B]` Jalankan 2 wajib bukti: Run Sukses & Run Gagal:**
   - **Run Sukses:** Jalankan dengan `VM_HOST=loglab@<IP_VM_B>`, `MONITOR_URL=https://<IP_HOST_B>:8443`, `CA_CERT=...`, `SOURCE_ENV=...` -> simpan ke `~/loglab-evidence/m11-arhasya-success.log`.
   - **Run Gagal (*Fail-Fast*):** Tambahkan sementara 1 byte `#` di akhir `models/baseline-v1/model.json` (atau gagalkan sementara 1 assertion di `tests/test_model.py`), jalankan `make pipeline-monitor` (`| tee ~/loglab-evidence/m11-arhasya-fail.log`), pastikan berhenti di `sha256sum -c model.json.sha256` (`FAILED`, exit non-zero) sebelum `rsync`/`restart` berjalan. Lalu **langsung pulihkan** `git checkout -- models/baseline-v1/model.json` dan verifikasi `sha256sum -c model.json.sha256` kembali `OK`!
5. **`[SSH VM B]` Lengkapi `docs/artefak/LogLab_M11_Automation-Workflow.md` & ekspor `.pdf` bersama Erna**, perbarui `docs/tugas/arhasya.md`, commit, push, PR ke `dev`.

#### Definisi Selesai (DoD) Arhasya — Modul 11
Arhasya dinyatakan **SELESAI** di Modul 11 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `scripts/pipeline_monitor.sh` executable (`0755`), `set -euo pipefail`, memverifikasi `model.json.sha256` sebelum deploy, dan `make pipeline-monitor` ada di `Makefile`.
- [ ] `test_pipeline_monitor_script_checks_model_sha256_and_uses_strict_mode` dan `make test` lulus (`0` fail).
- [ ] Log `m11-arhasya-success.log` (termasuk `SC-01,SC-04` sukses) dan `m11-arhasya-fail.log` (berhenti di gate sebelum menyentuh VM B) tersimpan utuh, serta file `models/baseline-v1/model.json` bersih sesuai `git diff`.
- [ ] `docs/artefak/LogLab_M11_Automation-Workflow.md` (+ `.pdf`) dan `docs/tugas/arhasya.md` terupdate, PR terbuka dan CI `success`.

---

## Modul 12 — System Security & Hardening

**Tujuan:** Mengaudit dan membuktikan konfigurasi keamanan nyata pada kedua VM secara kuantitatif dalam format **Before -> Hardening -> After** tanpa membocorkan secret.

![Diagram Alur Modul 12 Security Hardening](../architecture/assets/learning/m12-security-hardening.png)

[Sumber Mermaid](../architecture/assets/learning/m12-security-hardening.mmd).

### A. Tugas Detail Erna (VM A — `LogLab-Source-Erna`)
- **Branch Git:** `feat/m12-erna-hardening` (dari `dev` di `~/LogLab`)

#### Langkah-Langkah Spesifik Erna (M12)
1. **`[SSH VM A]` Buat `scripts/audit_source_security.sh` (`chmod +x`):**
   Script dijalankan dengan `sudo bash scripts/audit_source_security.sh`, wajib memiliki `set -uo pipefail`, **tidak pernah mencetak isi file `.env`/`.key`/`test-accounts.json`**, menghitung skor lulus/gagal dari **7 kontrol pasti**, dan keluar dengan exit code `0` hanya bila **7/7 `[PASS]`** (`1` bila ada `[FAIL]`):
   - **K-S1 (Listening Ports):** Output `ss -lntup` hanya mendengarkan TCP port `22` dan `8443` pada alamat IPv4 non-loopback (atau port simulator uji terpisah bila didokumentasikan — pada kondisi produksi harus hanya `22` & `8443`; tidak ada SQLite/port tak dikenal).
   - **K-S2 (Non-Root Process):** `ps -eo user=,args= | grep 'loglab.source_main:app'` berjalan sebagai `loglab-svc` (bukan `root`).
   - **K-S3 (Izin File Privat Persis via `stat -c '%a %U:%G'`):**
     - `/etc/loglab` == `750 root:loglab-svc`
     - `/etc/loglab/source.env` == `600 root:root`
     - `/etc/loglab/tls.key` == `640 root:loglab-svc`
     - `/etc/loglab/test-accounts.json` == `600 root:root`
     - `/var/lib/loglab` == `700 loglab-svc:loglab-svc`
   - **K-S4 (CA Private Key Absen):** `! test -e /etc/loglab/ca.key`.
   - **K-S5 (SSH Isolation):** `! runuser -u loglab-svc -- ls /home/loglab/.ssh >/dev/null 2>&1`.
   - **K-S6 (Firewall Default-Deny):** `nft list ruleset` memuat `table inet loglab_source`, `policy drop;` pada chain `input` dan `forward` (bukan `policy accept;`).
   - **K-S7 (Repo Clean):** `git ls-files | grep -E '\.(sqlite3|key|pem)$'` harus kosong (`0` baris).
2. **`[SSH VM A]` Tambah tes statis di `tests/test_deployment_source.py`:**
   `test_audit_source_security_script_valid_bash_and_checks_all_controls` (cek `bash -n`, memeriksa semua path kontrak `/etc/loglab/source.env`, `/etc/loglab/tls.key`, `ca.key`, `policy drop`, dan memastikan tidak ada perintah `cat /etc/loglab/`).
3. **`[SSH VM A]` Eksekusi Audit Before -> Hardening -> After:**
   - **Before (saat M09 masih memakai `LOGLAB_SKIP_FIREWALL=1`):**
     ```bash
     sudo bash scripts/audit_source_security.sh | tee ~/loglab-evidence/m12-erna-before.log ; echo "EXIT=$?"
     ```
     Harus terlihat `[FAIL]` pada K-S6 (`nftables` belum default-deny) sehingga `EXIT=1` menjadi baseline temuan nyata!
   - **Hardening (Aktifkan firewall aman tanpa memutus SSH host):**
     Cari subnet IP Laptop Erna yang terlihat di sesi SSH saat ini (`who --ips` atau `echo "$SSH_CONNECTION"`), lalu terapkan ke `LOGLAB_ALLOW_CIDR` (mis. `192.168.x.0/24` atau `<IP_HOST>/32` + `172.16.202.1/32` jika host-only):
     ```bash
     sudo LOGLAB_ALLOW_CIDR="<IP_HOST_ERNA_ATAU_SUBNET>" make setup-source
     ```
     *(Catat: pastikan console VMware VM A selalu siap sebagai cadangan pemulihan jika salah memasukkan IP SSH!)*
   - **After:**
     ```bash
     sudo bash scripts/audit_source_security.sh | tee ~/loglab-evidence/m12-erna-after.log ; echo "EXIT=$?"
     ```
     **Hasil wajib:** `7/7 [PASS]` dan `EXIT=0`.
4. **`[SSH VM A]` Isi bagian Source di `docs/artefak/LogLab_M12_Hardening-Checklist.xlsx`** (Sheet 1 `Baseline`, Sheet 2 `Hardening`, Sheet 3 `Verification`) dan perbarui `docs/tugas/erna.md`, lalu commit, push, dan buka PR ke `dev`.

#### Definisi Selesai (DoD) Erna — Modul 12
Erna dinyatakan **SELESAI** di Modul 12 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `scripts/audit_source_security.sh` memeriksa 7 kontrol K-S1..K-S7 secara deterministik dan unit test di `tests/test_deployment_source.py` + `make test` lulus (`0` fail).
- [ ] Tersimpan bukti **Before** (`m12-erna-before.log`, K-S6 `[FAIL]`) dan **After** (`m12-erna-after.log`, **7/7 `[PASS]`**, `EXIT=0`).
- [ ] `systemctl is-active loglab-source` tetap `active` dan Laptop Erna tetap dapat memanggil `https://<IP_VM_A>:8443/health` setelah firewall aktif.
- [ ] Checklist Before/Hardening/After VM A masuk `LogLab_M12_Hardening-Checklist.xlsx`, `erna.md` terupdate, PR ke `dev` terbuka dan CI `success`.

---

### B. Tugas Detail Arhasya (VM B — `LogLab-Monitor-Arhasya` + Nginx)
- **Branch Git:** `feat/m12-arhasya-hardening` (dari `dev` di `~/LogLab`)

#### Langkah-Langkah Spesifik Arhasya (M12)
1. **`[SSH VM B]` Buat `scripts/audit_monitor_security.sh` (`chmod +x`):**
   Memeriksa **8 kontrol pasti** (`[PASS]`/`[FAIL]`, exit `0` hanya jika semua lulus):
   - **K-M1 (Listening Ports):** `ss -lntup` hanya port `22` dan `8443`.
   - **K-M2 (Non-Root Process):** `loglab.monitor_main:app` berjalan sebagai `loglab-svc`.
   - **K-M3 (Izin File Privat Persis via `stat -c '%a %U:%G'`):**
     - `/etc/loglab` == `750 root:loglab-svc`
     - `/etc/loglab/monitor.env` == `600 root:root`
     - `/etc/loglab/tls.key` == `640 root:loglab-svc`
     - `/var/lib/loglab` == `700 loglab-svc:loglab-svc`
     - `/var/backups/loglab` == `700 loglab-svc:loglab-svc`
     - `/var/lib/loglab/model.json` & `model.json.sha256` == `640 loglab-svc:loglab-svc`
   - **K-M4 (CA Private Key Absen):** `! test -e /etc/loglab/ca.key`.
   - **K-M5 (SSH Isolation):** `! runuser -u loglab-svc -- ls /home/loglab/.ssh >/dev/null 2>&1`.
   - **K-M6 (Firewall Default-Deny):** `nft list ruleset` memuat `table inet loglab_monitor` dan `policy drop` pada chain `input` & `forward`; port `22` tidak boleh memiliki rule `0.0.0.0/0` ataupun mengizinkan IP Source (`172.16.202.21`).
   - **K-M7 (Header Keamanan HTTP Console):** `curl -sI --cacert /etc/loglab/ca.crt https://127.0.0.1:8443/login` harus mengembalikan ketiga header berikut (cek case-insensitive):
     - `Content-Security-Policy`
     - `Cache-Control: no-store`
     - `X-Content-Type-Options: nosniff`
   - **K-M8 (Kebersihan Repo + Guard Forwarder/Nginx):** `git ls-files | grep -E '\.(sqlite3|key|pem)$'` kosong; jika file config Nginx `http` (`loglab-monitor-https`) aktif di host, pastikan memuat `server_tokens off`, `client_max_body_size 16k`, dan `proxy_ssl_verify on`. Jika memakai L4 `netsh portproxy` (deviasi *Smart App Control*), catat sebagai L4-only dan buktikan Windows Firewall + `K-M7` di Uvicorn VM B tetap melindungi header dan ukuran payload.
2. **`[SSH VM B]` Tambah tes statis di `tests/test_deployment.py`:** `test_audit_monitor_security_script_valid_bash_and_checks_all_controls` (dan pastikan `tests/test_console.py` sudah menguji `CSP`, `Cache-Control`, `X-Content-Type-Options`).
3. **`[SSH VM B]` Eksekusi Audit Before -> Hardening -> After:**
   - **Before:** `sudo bash scripts/audit_monitor_security.sh | tee ~/loglab-evidence/m12-arhasya-before.log ; echo "EXIT=$?"` (K-M6 `[FAIL]` saat firewall dilewati).
   - **Hardening:**
     ```bash
     sudo LOGLAB_ALLOW_CIDR="<IP_HOST_ARHASYA_ATAU_SUBNET>" make setup-monitor
     ```
     *(Jika mode host-only aktif dan ingin mengizinkan VM A langsung ke `8443`, tambah `LOGLAB_SOURCE_PEER_IP="172.16.202.21"`.)*
   - **After:** `sudo bash scripts/audit_monitor_security.sh | tee ~/loglab-evidence/m12-arhasya-after.log ; echo "EXIT=$?"` -> wajib **8/8 `[PASS]`**, `EXIT=0`.
   - **Uji Negatif dari Host Laptop Arhasya:** Simpan output `curl -sI --cacert ~/Downloads/loglab-ca.crt https://<IP_HOST_B>:8443/login` yang memperlihatkan header keamanan masih utuh melewati Nginx.
4. **`[SSH VM B]` Gabungkan hasil VM B ke `docs/artefak/LogLab_M12_Hardening-Checklist.xlsx`**, perbarui `docs/tugas/arhasya.md`, commit, push, PR ke `dev`.

#### Definisi Selesai (DoD) Arhasya — Modul 12
Arhasya dinyatakan **SELESAI** di Modul 12 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `scripts/audit_monitor_security.sh` memeriksa 8 kontrol K-M1..K-M8 secara deterministik, tes `tests/test_deployment.py` & `make test` lulus (`0` fail).
- [ ] Tersimpan bukti **Before** (`m12-arhasya-before.log`) dan **After** (`m12-arhasya-after.log`, **8/8 `[PASS]`**, `EXIT=0`), ditambah header `curl -sI` melalui Nginx.
- [ ] `systemctl is-active loglab-monitor` tetap `active` dan dashboard tetap bisa diakses dari Laptop B setelah firewall aktif.
- [ ] `docs/artefak/LogLab_M12_Hardening-Checklist.xlsx` lengkap 3 sheet untuk kedua VM, `arhasya.md` terupdate, PR terbuka dan CI `success`.

---

## Modul 13 — Failure Simulation & Recovery

**Tujuan:** Menutup seluruh temuan M08 (unit backup & restore drill Source, serta CLI pemulihan model Monitor) dan membuktikan ketahanan operasional saat terjadi outage 60 detik maupun korupsi model ML.

![Diagram Alur Modul 13 Failure Simulation dan Recovery](../architecture/assets/learning/m13-failure-recovery.png)

[Sumber Mermaid](../architecture/assets/learning/m13-failure-recovery.mmd).

### A. Tugas Detail Erna (VM A — Outage 60 Detik + Backup/Restore Source)
- **Branch Git:** `feat/m13-erna-recovery` (dari `dev` di `~/LogLab`)

#### Langkah-Langkah Spesifik Erna (M13)
1. **`[SSH VM A]` Buat `deployment/source/loglab-source-backup.service` dan `.timer`:**
   Gunakan konfigurasi identik dengan pola `deployment/monitor/loglab-monitor-backup.*`:
   - `loglab-source-backup.service`:
     - `[Unit]`: `Description=Backup harian database LogLab Source (OP-03)`
     - `[Service]`: `Type=oneshot`, `User=loglab-svc`, `Group=loglab-svc`, `WorkingDirectory=/home/loglab/LogLab`
     - `ExecStart=/home/loglab/LogLab/.venv/bin/python -m loglab.backup --source /var/lib/loglab/source.sqlite3 --destination /var/backups/loglab/source-daily.sqlite3`
     - Hardening: `NoNewPrivileges=true`, `PrivateTmp=true`, `ProtectSystem=strict`, `ProtectHome=read-only`, `ReadWritePaths=/var/backups/loglab`
   - `loglab-source-backup.timer`:
     - `[Timer]`: `OnCalendar=daily`, `Persistent=true`, `[Install] WantedBy=timers.target`
2. **`[SSH VM A]` Buat `deployment/source/restore_drill.py`:**
   - Default CLI: `--backup` (`/var/backups/loglab/source-daily.sqlite3`), `--live` (`/var/lib/loglab/source.sqlite3`).
   - Fungsi wajib: `drill(backup: Path, live: Path | None) -> tuple[bool, list[str]]`:
     - Salin `backup` ke `tempfile.TemporaryDirectory` (`restored.sqlite3`) tanpa pernah mengubah file backup asli.
     - Jalankan pada salinan: `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, `PRAGMA user_version`.
     - Hitung read-only baris tabel Source (`auth_accounts`, `outbox` total & per state `'pending'/'acked'/'held'`, `counters`, `meta`).
     - Jika `--live` ada, bandingkan `accepted_local` pada `counters` live `>=` backup.
     - Cetak rincian lalu baris akhir tepat: `HASIL: LULUS` (return code `0`) atau `HASIL: GAGAL` (return code `1`).
3. **`[SSH VM A]` Perbarui `deployment/source/setup.sh` *(JANGAN merusak assertion `tests/test_deployment_source.py`)*:**
   - Tambahkan `BACKUP_DIR="/var/backups/loglab"`.
   - Di `ensure_service_user_and_dirs()`, buat `$BACKUP_DIR` (`install -d -o "$SERVICE_USER" -g "$SERVICE_USER" -m 0700 "$DATA_DIR" "$BACKUP_DIR"` — hati-hati: perhatikan `tests/test_deployment_source.py` baris 101 yang mengecek regex `install -d -o "\$SERVICE_USER" -g "\$SERVICE_USER" -m 0700 "\$DATA_DIR"`! **Solusi aman:** tulis 2 baris terpisah agar assertion existing tetap cocok:
     ```bash
     install -d -o "$SERVICE_USER" -g "$SERVICE_USER" -m 0700 "$DATA_DIR"
     install -d -o "$SERVICE_USER" -g "$SERVICE_USER" -m 0700 "$BACKUP_DIR"
     ```
     ).
   - Di `install_units()`, ikut salin `loglab-source-backup.service` dan `loglab-source-backup.timer` ke `${UNIT_DIR}`.
   - Di `start_service()`, tambahkan `systemctl enable --now loglab-source-backup.timer >/dev/null`.
4. **`[SSH VM A]` Tambah unit test di `tests/test_deployment_source.py`:**
   Tambahkan `BackupUnitTests` (cek `--source /var/lib/loglab/source.sqlite3`, `--destination /var/backups/loglab/source-daily.sqlite3`, `User=loglab-svc`, `Persistent=true`) dan `SourceRestoreDrillTests` (backup valid -> `LULUS` + sha256 file backup asli tetap; backup korup/tidak ada -> `GAGAL`). Jalankan `make check-contract` dan `make test`.
5. **`[SSH VM A]` Jalankan ulang `sudo LOGLAB_ALLOW_CIDR="<CIDR>" make setup-source`** agar backup unit + folder `/var/backups/loglab` terpasang.
6. **`[SSH VM A]` Jalankan Simulasi F-S1 (Monitor Outage 60 Detik via `peer_sim`):**
   - Nyalakan `peer_sim monitor` di SSH Terminal ke-2.
   - Catat `/_sim/summary` awal (`stored_before`) dan jumlah outbox awal (`acked_before`).
   - Matikan sementara penerimaan dengan mengubah `peer_sim` ke `down_503`:
     ```bash
     curl -s --cacert ~/loglab-bundle-erna/ca.crt \
       -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" \
       -d '{"mode":"down_503"}' https://127.0.0.1:9443/_sim/fault
     ```
   - Kirim **5 login berturut-turut** ke `https://<IP_VM_A>:8443/api/v1/login` (kombinasi sukses & gagal `demo-user-01`/`02`). Catat timestamp `T0`.
   - **Verifikasi saat outage:** Semua 5 request login tetap merespons HTTP `200`/`401` normal, dan di SQLite Source terdapat tepat **5 baris `pending`** baru (`acked` belum bertambah).
   - Tunggu **60 detik**, lalu pada `T1` kembalikan `peer_sim` ke `normal`:
     ```bash
     curl -s --cacert ~/loglab-bundle-erna/ca.crt \
       -H "Authorization: Bearer <TOKEN>" -H "Content-Type: application/json" \
       -d '{"mode":"normal"}' https://127.0.0.1:9443/_sim/fault
     ```
   - Catat `T2` saat `outbox pending == 0` (`T2 - T1` = durasi recovery) dan verifikasi `/_sim/summary` mencatat `stored_count == stored_before + 5` (**0 hilang, 0 duplikat**). Simpan seluruh log ke `~/loglab-evidence/m13-erna-fs1.log`.
7. **`[SSH VM A]` Jalankan Simulasi F-S2 (Backup & Restore Drill Source):**
   ```bash
   sudo systemctl start loglab-source-backup.service
   sudo -u loglab-svc .venv/bin/python deployment/source/restore_drill.py \
     --backup /var/backups/loglab/source-daily.sqlite3 \
     --live /var/lib/loglab/source.sqlite3 | tee ~/loglab-evidence/m13-erna-fs2.log
   ```
   Pastikan baris terakhir mencetak `HASIL: LULUS`.
8. **`[SSH VM A]` Tulis bagian F-S1 & F-S2 ke `docs/artefak/LogLab_M13_Recovery-Report.md`**, perbarui `docs/tugas/erna.md`, commit, push, PR ke `dev`.

#### Definisi Selesai (DoD) Erna — Modul 13
Erna dinyatakan **SELESAI** di Modul 13 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `deployment/source/loglab-source-backup.service`, `.timer`, dan `deployment/source/restore_drill.py` ada, terpasang oleh `setup.sh`, dan `systemctl is-active loglab-source-backup.timer` bernilai `active`.
- [ ] `BackupUnitTests` dan `SourceRestoreDrillTests` di `tests/test_deployment_source.py` + `make test` lulus (`0` fail).
- [ ] F-S1 terbukti di log nyata VM A: selama `down_503` 60 detik, 5 login tetap melayani user (`outbox pending = 5`); setelah `normal`, 5 event masuk ke `peer_sim` (`0` hilang, `0` duplikat, `pending = 0`).
- [ ] F-S2 `restore_drill.py` mencetak `integrity_check : ok`, `foreign_key_check: bersih`, dan `HASIL: LULUS`.
- [ ] Bagian Source di `LogLab_M13_Recovery-Report.md` (timeline `T0/T1/T2` aktual) & `erna.md` terupdate, PR ke `dev` terbuka dan CI `success`.

---

### B. Tugas Detail Arhasya (VM B — Simulasi Model Failure + Restore Monitor)
- **Branch Git:** `feat/m13-arhasya-recovery` (dari `dev` di `~/LogLab`)

#### Langkah-Langkah Spesifik Arhasya (M13)
1. **`[SSH VM B]` Tambah CLI `retry-failed` di `src/loglab/model.py`:**
   Tambahkan fungsi `main(argv: list[str] | None = None) -> int` dan blok `if __name__ == "__main__": raise SystemExit(main())` di akhir `src/loglab/model.py`:
   - Subcommand `retry-failed`:
     - `--db` (`Path`, wajib)
     - `--model` (`Path`, wajib)
     - Memuat paket `pkg = load_model(args.model)`, memanggil `reset_count = retry_failed(args.db, pkg.model_hash)`, lalu memanggil `inferred = infer_pending(args.db, pkg, None, datetime.now(timezone.utc))`, dan mencetak `retry_failed_ok reset=<N> inferred=<M>`.
2. **`[SSH VM B]` Tambah unit test di `tests/test_model.py`:**
   `test_cli_retry_failed_recovers_after_model_restored`: menggunakan `TemporaryDirectory` & DB temp, uji saat `model.json` diubah (`hash_mismatch` -> `state='failed', label=None, reason='model_unavailable:hash_mismatch'`), lalu setelah `model.json` dikembalikan dan `loglab.model.main(["retry-failed", ...])` dipanggil -> status kembali menjadi `state='succeeded'`.
3. **`[SSH VM B]` Buat `scripts/drill_monitor_model_failure.sh` (`chmod +x`):**
   Script **wajib bekerja pada direktori temp terisolasi (`mktemp -d`)** agar tidak pernah merusak DB produksi `/var/lib/loglab/monitor.sqlite3`, mendemonstrasikan siklus 3 fase:
   - Salin DB uji & `models/baseline-v1/model.json` + `.sha256` ke folder temp -> jalankan `infer_pending` -> cetak `state=succeeded`.
   - Modifikasi 1 byte pada `model.json` salinan di temp -> `infer_pending` -> pastikan `state=failed` & `reason=model_unavailable:hash_mismatch`.
   - Salin kembali `model.json` asli -> jalankan `.venv/bin/python -m loglab.model retry-failed --db ... --model ...` -> pastikan kembali `state=succeeded`.
   Jalankan tes & skrip ini:
   ```bash
   make check-contract
   make test
   bash scripts/drill_monitor_model_failure.sh | tee ~/loglab-evidence/m13-arhasya-script.log
   ```
4. **`[SSH VM B]` Jalankan Simulasi F-M1 (Simulasi Model Korup Nyata di VM B — terkontrol):**
   - **Langkah 1 (Backup model asli dahulu!):**
     ```bash
     sudo cp -p /var/lib/loglab/model.json /var/backups/loglab/model.json.bak
     ```
   - **Langkah 2 (Simulasi hash_mismatch):** Timpa sementara `/var/lib/loglab/model.json` dengan salinan yang sedikit diubah (mis. ubah `"threshold": 0.8` menjadi `"threshold": 0.8001` tanpa mengubah `.sha256`), lalu `sudo systemctl restart loglab-monitor.service`.
   - **Langkah 3 (Kirim `SC-04` lewat Nginx):**
     ```bash
     .venv/bin/python -m loglab.peer_sim source \
       --monitor-url "https://${IP_HOST_B}:8443" \
       --ca ~/loglab-bundle-arhasya/ca.crt \
       --env-file ~/loglab-bundle-arhasya/source/source.env \
       --state-file ~/loglab-evidence/m13-peer-source-state.json \
       --scenario SC-04
     sleep 6
     ```
     Buka browser `https://<IP_HOST_B>:8443/snapshots`, **screenshot evidence gagal** yang memperlihatkan hasil ML `failed` dengan alasan `model_unavailable:hash_mismatch` (**TIDAK** dilabeli `normal`!).
   - **Langkah 4 (Recovery):**
     ```bash
     sudo cp -p /var/backups/loglab/model.json.bak /var/lib/loglab/model.json
     sudo chown loglab-svc:loglab-svc /var/lib/loglab/model.json
     sudo chmod 0640 /var/lib/loglab/model.json
     sudo bash -c 'cd /var/lib/loglab && sha256sum -c model.json.sha256'
     sudo -u loglab-svc .venv/bin/python -m loglab.model retry-failed \
       --db /var/lib/loglab/monitor.sqlite3 --model /var/lib/loglab/model.json
     sudo systemctl restart loglab-monitor.service
     ```
     Refresh dashboard dan **screenshot evidence pulih** (`SC-04` ML kembali `succeeded` / `suspicious`).
5. **`[SSH VM B]` Jalankan Simulasi F-M2 (Backup & Restore Drill Monitor):**
   ```bash
   sudo systemctl start loglab-monitor-backup.service
   sudo -u loglab-svc .venv/bin/python deployment/monitor/restore_drill.py | tee ~/loglab-evidence/m13-arhasya-fm2.log
   ```
   Pastikan baris akhir mencetak `HASIL: LULUS`.
6. **`[SSH VM B]` Gabungkan F-M1 & F-M2 ke `docs/artefak/LogLab_M13_Recovery-Report.md` + ekspor `.pdf` bersama Erna**, perbarui `docs/tugas/arhasya.md`, commit, push, PR ke `dev`.

#### Definisi Selesai (DoD) Arhasya — Modul 13
Arhasya dinyatakan **SELESAI** di Modul 13 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `src/loglab/model.py` menyediakan CLI `retry-failed` dan `scripts/drill_monitor_model_failure.sh` lulus tanpa menyentuh DB aktif.
- [ ] Unit test `test_cli_retry_failed_recovers_after_model_restored` dan seluruh `make test` lulus (`0` fail).
- [ ] F-M1 di VM B terbukti dengan 2 screenshot dashboard: status `failed` (`model_unavailable:hash_mismatch`) saat korup, lalu kembali `succeeded` setelah `model.json` dipulihkan & `retry-failed` dijalankan (dan `sha256sum -c` kembali `OK`).
- [ ] F-M2 `deployment/monitor/restore_drill.py` mencetak `HASIL: LULUS`.
- [ ] `LogLab_M13_Recovery-Report.md` (+ `.pdf`) dan `arhasya.md` terupdate, PR ke `dev` terbuka dan CI `success`.

---

## Modul 14 — SLI, SLO & Reliability

**Tujuan:** Mengukur **SLI (Service Level Indicator)** dengan beban terkontrol, menguji pemenuhan **SLO (Service Level Objective)** sesuai batas resource VM (`1 vCPU/1 GiB` & `2 vCPU/2 GiB`), dan merumuskan minimal 1 rencana peningkatan keandalan per service.

![Diagram Alur Modul 14 SLI SLO dan Reliability](../architecture/assets/learning/m14-sli-slo.png)

[Sumber Mermaid](../architecture/assets/learning/m14-sli-slo.mmd).

### A. Tugas Detail Erna (VM A — SLI/SLO Source)
- **Branch Git:** `feat/m14-erna-sli-slo` (dari `dev` di `~/LogLab`)

#### Langkah-Langkah Spesifik Erna (M14)
1. **`[SSH VM A]` Siapkan file password uji privat di luar Git:**
   Ambil password `demo-user-01` dari `~/loglab-bundle-erna/KREDENSIAL-PRIVAT.txt`, simpan tepat satu baris ke file privat:
   ```bash
   printf '%s' '<PASSWORD_DEMO_01>' > ~/loglab-evidence/demo-user-01.pass
   chmod 0600 ~/loglab-evidence/demo-user-01.pass
   ```
2. **`[SSH VM A]` Buat `scripts/measure_source_slo.py` dengan spesifikasi persis ini:**
   - **Argumen CLI:** `--url`, `--ca`, `--username`, `--password-file` (`Path`, baca UTF-8 dan `.strip()`, jangan terima `--password` lewat argv!), `--count` (int, default `100`), `--rps` (float, default `5.0`), `--csv-out` (`Path`, wajib), `--json-out` (`Path`, wajib).
   - **Perilaku:** Melakukan `count` request `POST <url>/api/v1/login` sesuai laju `rps`, mengukur latency dengan `time.monotonic()`, menganggap `ok = True` jika HTTP `200`, menulis CSV mentah berkolom `index,http_status,latency_ms,ok`, menghitung `success_rate`, `p50_ms`, `p95_ms`, `max_ms`, serta mengevaluasi SLO `availability >= 0.99` (`SLI-S1`) dan `p95_ms <= 250.0` (`SLI-S2`), lalu menulis ringkasan ke `--json-out` dan `stdout`.
   - **Exit code:** `0` jika kedua SLO `passed == True`, `1` jika tidak.
3. **`[SSH VM A]` Buat unit test `tests/test_slo_source.py`:**
   Uji helper perhitungan persentil `p50`/`p95` secara eksak, validasi bahwa CSV memiliki jumlah baris header + data yang benar, dan status `slo_passed` bernilai `True`/`False` tepat pada ambang `250.0 ms` & `0.99` memakai mock transport. Jalankan `make check-contract` dan `make test`.
4. **`[SSH VM A]` Jalankan Pengukuran 3 Target SLI/SLO Source Nyata:**
   - **Skenario Normal (`SLI-S1` & `SLI-S2`, `peer_sim monitor` hidup di SSH Terminal ke-2):**
     ```bash
     .venv/bin/python scripts/measure_source_slo.py \
       --url "https://${IP_VM_A}:8443" \
       --ca ~/loglab-bundle-erna/ca.crt \
       --username demo-user-01 \
       --password-file ~/loglab-evidence/demo-user-01.pass \
       --count 100 --rps 5 \
       --csv-out ~/loglab-evidence/m14-source-normal.csv \
       --json-out ~/loglab-evidence/m14-source-normal.json
     ps -o pid,rss,vsz,comm -u loglab-svc | tee ~/loglab-evidence/m14-source-rss.txt
     ```
     **Target lulus:** `SLI-S1 >= 99%`, `SLI-S2 p95_ms <= 250 ms`, dan `rss <= 262144` KiB (`256 MiB`, SRS `OP-04`).
   - **Skenario Monitor Down (`SLI-S1 outage` + `SLI-S3` Backlog Recovery 50 event):**
     1. Set `peer_sim monitor` ke `down_503`.
     2. Jalankan `measure_source_slo.py` dengan `--count 50 --rps 5` ke `m14-source-outage.csv`/`.json` -> pastikan `SLI-S1` tetap `>= 99%` walau `peer_sim` mati!
     3. Kembalikan `peer_sim monitor` ke `normal`, catat waktu hingga `outbox pending == 0` -> pastikan **`SLI-S3 <= 30 detik`**.
5. **`[SSH VM A]` Isi Sheet 1–4 VM A pada `docs/artefak/LogLab_M14_Reliability-Evidence.xlsx`** + perbarui `docs/tugas/erna.md`, commit, push, PR ke `dev`.

#### Definisi Selesai (DoD) Erna — Modul 14
Erna dinyatakan **SELESAI** di Modul 14 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `scripts/measure_source_slo.py` (membaca password dari `--password-file`) dan `tests/test_slo_source.py` + `make test` lulus (`0` fail).
- [ ] File CSV mentah (`m14-source-normal.csv`, `m14-source-outage.csv`) & JSON hasil pengukuran di VM A tersimpan di `~/loglab-evidence/`.
- [ ] Semua 3 SLI/SLO + Resource Guard terukur dan memenuhi ambang (`SLI-S1 >= 99%`, `SLI-S2 p95 <= 250 ms`, `SLI-S3 <= 30s`, `RSS <= 256 MiB`), atau jika ada gap tercatat analisis sebab & perbaikannya di Sheet 3–4.
- [ ] Data Source di `LogLab_M14_Reliability-Evidence.xlsx` dan `erna.md` terupdate, zero secret di Git, PR ke `dev` terbuka dan CI `success`.

---

### B. Tugas Detail Arhasya (VM B — SLI/SLO Monitor & ML)
- **Branch Git:** `feat/m14-arhasya-sli-slo` (dari `dev` di `~/LogLab`)

#### Langkah-Langkah Spesifik Arhasya (M14)
1. **`[SSH VM B]` Buat `scripts/measure_monitor_slo.py` dengan spesifikasi persis ini:**
   - **Argumen CLI:** `--monitor-url`, `--ca`, `--env-file` (opsional), `--token` (opsional), `--db` (opsional `Path` DB monitor untuk menghitung snapshot/durasi analisis), `--count` (default `300`), `--rps` (default `5.0`), `--csv-out` (`Path`, wajib), `--json-out` (`Path`, wajib).
   - **Perilaku:** Memakai `loglab.peer_sim.run_load_test(...)` (atau fungsi helper yang memanggil transport `httpx.Client` per event agar latency tiap request dapat ditulis ke CSV `index,http_status,latency_ms,ok` lalu digabung dengan ringkasan `run_load_test`), mengukur `SLI-M1` (`success_rate >= 0.99`), `SLI-M2` (`p95_ms <= 1000.0`), dan jika `--db` + journal atau DB cycle dicek, mencatat `SLI-M3` (`analysis_cycle p95 <= 5000.0 ms`).
   - **Exit code:** `0` jika SLO lulus, `1` jika gagal.
2. **`[SSH VM B]` Buat unit test `tests/test_slo_monitor.py`:**
   Uji fungsi evaluasi ambang SLO (`SLI-M1 >= 0.99`, `SLI-M2 <= 1000.0`, `SLI-M3 <= 5000.0`) dan pembuatan file CSV/JSON keluaran dengan mock. Jalankan `make check-contract` dan `make test`.
3. **`[SSH VM B]` Jalankan Uji Beban Nyata melewati Nginx (`300 req @ 5 rps` = ~60 detik penuh):**
   ```bash
   .venv/bin/python scripts/measure_monitor_slo.py \
     --monitor-url "https://${IP_HOST_B}:8443" \
     --ca ~/loglab-bundle-arhasya/ca.crt \
     --env-file ~/loglab-bundle-arhasya/source/source.env \
     --db /var/lib/loglab/monitor.sqlite3 \
     --count 300 --rps 5 \
     --csv-out ~/loglab-evidence/m14-monitor-load.csv \
     --json-out ~/loglab-evidence/m14-monitor-load.json
   sleep 6
   sudo journalctl -u loglab-monitor.service -n 20 --no-pager | grep analysis_cycle | tee ~/loglab-evidence/m14-monitor-cycles.log
   ps -o pid,rss,vsz,comm -u loglab-svc | tee ~/loglab-evidence/m14-monitor-rss.txt
   ```
   **Target lulus:**
   - `SLI-M1` (*Ingest Success Rate*): `>= 99%`
   - `SLI-M2` (*Ingest Receipt p95 Latency* lewat Nginx/HTTPS): `<= 1000 ms`
   - `SLI-M3` (*Analysis + ML Cycle `duration_ms` p95*): `<= 5000 ms`
   - *Resource Guard:* `rss <= 786432` KiB (`768 MiB`, SRS `OP-04`).
4. **`[SSH VM B]` Lengkapi `docs/artefak/LogLab_M14_Reliability-Evidence.xlsx`** (Sheet 1–4 lengkap untuk kedua VM, min. 1 improvement plan konkret per service), perbarui `docs/tugas/arhasya.md`, commit, push, PR ke `dev`.

#### Definisi Selesai (DoD) Arhasya — Modul 14
Arhasya dinyatakan **SELESAI** di Modul 14 **hanya jika semua poin di bawah bernilai YA**:
- [ ] `scripts/measure_monitor_slo.py` dan `tests/test_slo_monitor.py` + `make test` lulus (`0` fail).
- [ ] Uji beban `300 req @ 5 rps` via Nginx menghasilkan CSV mentah & JSON ringkasan nyata di `~/loglab-evidence/`, plus log `analysis_cycle` dan `RSS`.
- [ ] Hasil `SLI-M1`, `SLI-M2`, `SLI-M3`, dan `Peak RSS` tercatat jujur di Sheet 2–3 (lulus ambang, atau gap terdokumentasi + rencana perbaikan di Sheet 4).
- [ ] Workbook `LogLab_M14_Reliability-Evidence.xlsx` lengkap dan `arhasya.md` terupdate, PR ke `dev` terbuka dan CI `success`.

---

## Modul 15 — Integrated Engineering System (Konsolidasi & Uji Nyata 2 VM)

**Tujuan:** Melakukan **Feature Freeze** (tidak ada fitur baru lagi), menggabungkan seluruh pekerjaan M09–M14 ke `staging` dan `production`, serta memverifikasi komunikasi nyata **VM A Erna -> VM B Arhasya** pada commit yang identik.

![Diagram Alur Modul 15 Integrated Engineering System](../architecture/assets/learning/m15-integrated-system.png)

[Sumber Mermaid](../architecture/assets/learning/m15-integrated-system.mmd).

### A. Tugas Detail Erna (VM A — Source)
- **PR Terakhir sebelum Freeze (`feat/m15-erna-evidence` -> `dev`):**
  1. **`[SSH VM A]` Buat `deployment/source/evidence.py`:**
     Tiru persis struktur `deployment/monitor/evidence.py`, jalankan kelompok unit test Source (`tests.test_source`, `tests.test_sender`, `tests.test_deployment_source`, `tests.test_health_source`, `tests.test_slo_source`), `make check-contract`, `make test-contract`, dan `make test`; simpan log mentah di `~/loglab-evidence/erna-<timestamp>.log` dan cetak tabel ringkasan Markdown ke stdout. Commit, push, merge ke `dev`.
- **Eksekusi Uji Gabungan 2 VM (commit `staging` SAMA persis dengan Arhasya):**
  *(Bisa menggunakan host integrasi Windows 11 `vmware-host-only` `.21`/`.22` sesuai acceptance kontrak `1.1.0`, atau lintas laptop `dev-remote` + Nginx sebelum merge akhir `production` — **uji final acceptance wajib pada profil `vmware-host-only`**.)*
  2. Sinkronkan VM A ke `staging` (`git fetch origin && git switch staging && git pull --ff-only`), jalankan `sudo make setup-source LOGLAB_BUNDLE=...` dengan bundle yang berpasangan dengan VM B Arhasya (`LOGLAB_SOURCE_TOKEN` sama, `LOGLAB_MONITOR_URL` mengarah ke VM B).
  3. Jalankan skenario integrasi `INT-01`, `INT-02`, dan `INT-03`:
     - Kirim login sukses & gagal (`SC-01`, `SC-02`, `SC-04`, `SC-05`, `SC-06` via `https://172.16.202.21:8443/api/v1/login`).
     - Jalankan outage nyata: Arhasya menghentikan `loglab-monitor.service` di VM B selama **60 detik**, Erna mengirim 5 login (`outbox pending = 5`), lalu Arhasya menyalakan `loglab-monitor.service` lagi dan Erna membuktikan `outbox pending == 0` dalam `<= 30 detik`.
     - Jalankan `.venv/bin/python deployment/source/evidence.py` dan simpan hasilnya.

#### Definisi Selesai (DoD) Erna — Modul 15
- [ ] `deployment/source/evidence.py` sudah masuk `dev`/`staging` dan berjalan lulus `0` error.
- [ ] Commit `git rev-parse HEAD` di VM A **sama persis** dengan VM B (`staging`).
- [ ] Seluruh event uji nyata `INT-01..INT-03` (termasuk outage 60 detik VM B mati nyata) berstatus `acked` dengan `0` event hilang dan `0` event duplikat.
- [ ] `make check-contract`, `make test`, dan `deployment/source/restore_drill.py` pada `staging` berstatus `LULUS`.

---

### B. Tugas Detail Arhasya (VM B — Monitor)
1. **`[SSH VM B]` Sinkronkan VM B ke commit `staging` yang sama persis dengan VM A Erna**, pastikan `sudo make setup-monitor LOGLAB_BUNDLE=...` terpasang dengan profil `vmware-host-only` (`172.16.202.22:8443`) dan `sha256sum -c /var/lib/loglab/model.json.sha256` = `OK`.
2. Jalankan `.venv/bin/python deployment/monitor/evidence.py` dan simpan log mentahnya.
3. **Verifikasi `INT-04`, `INT-05`, dan `INT-06` bersama Erna:**
   - Buka dashboard VM B (`https://172.16.202.22:8443/snapshots`), konfirmasi seluruh snapshot dari login nyata VM A tampil (`SC-01..SC-06` `READY` + perbedaan **`SC-06` Rules=`normal` vs ML=`suspicious`** + `SC-08` `OPEN` sebelum window ditutup).
   - Verifikasi heartbeat & watermark `source_status` cocok dengan database `source.sqlite3` Erna (`committed_sequence == acknowledged_sequence`).
   - Jalankan `deployment/monitor/restore_drill.py` akhir -> wajib `HASIL: LULUS`.
4. Bersama Erna, berikan persetujuan PR `staging -> production`.

#### Definisi Selesai (DoD) Arhasya — Modul 15
- [ ] Commit `git rev-parse HEAD` di VM B identik dengan VM A (`staging` / `production`).
- [ ] `deployment/monitor/evidence.py`, `make test`, dan `restore_drill.py` lulus `0` error.
- [ ] Dashboard Monitor menampilkan data asli dari VM A Erna untuk `SC-01..SC-08`, model `lr-baseline-1.0.0` aktif, dan nol inkonsistensi sequence.

### C. Titik Gabung & DoD Integrator (Modul 15)
- Merge `staging -> production`, lalu bekukan kandidat rilis:
  ```bash
  git switch production && git pull --ff-only
  git tag -a final-candidate -m "Final engineering system candidate"
  git push origin final-candidate
  ```
- Selesaikan `docs/artefak/LogLab_M15_Final-Engineering-System.md` & `.pdf` (Final Technical Docs, tabel status acceptance `EP/AA/ML/UI/OP`, known issues, dan Demo Plan 6–8 menit).

---

## Modul 16 — Demonstration & Technical Defense

**Tujuan:** Mempresentasikan sistem berjalan pada 2 VM nyata (bukan localhost pengembang) sesuai skrip demo 6–8 menit dan mempertahankan keputusan teknis secara individu.

![Diagram Alur Modul 16 Demonstration dan Technical Defense](../architecture/assets/learning/m16-defense-submission.png)

[Sumber Mermaid](../architecture/assets/learning/m16-defense-submission.mmd).

### A. Skenario Demo Live 6–8 Menit (Langkah per Menit, VM A vs VM B)

| Waktu | PIC | Aksi Konkret di VM / Browser | Output Wajib yang Ditunjukkan ke Penguji |
| --- | --- | --- | --- |
| **00:00–01:00** | Erna & Arhasya | Tunjukkan `git rev-parse --short HEAD` (`final-candidate`), `systemctl status loglab-source` (VM A `.21`) & `loglab-monitor` (VM B `.22`) | Kedua VM Debian 13 aktif pada tag rilis yang sama, firewall `nftables` `policy drop` aktif |
| **01:00–02:30** | **Erna (VM A)** | Buka `https://172.16.202.21:8443/login` & kirim `SC-01` + `SC-04` (`demo-user-01`); tunjukkan `outbox` `acked` | Login berfungsi normal, password & token HMAC tidak pernah dikirim ke Monitor |
| **02:30–04:00** | **Arhasya (VM B)** | Buka `https://172.16.202.22:8443/` -> `/snapshots`, tampilkan `lr-baseline-1.0.0`, `SC-04` (`suspicious`/`suspicious`), **`SC-06` (`Rules=normal` vs `ML=suspicious`)**, & `SC-08` (`OPEN`/`ineligible`) | Penjelasan fitur `login-window-v1`, perbedaan rules statis vs model LR, dan Quality Gate |
| **04:00–05:30** | **Erna + Arhasya** | Arhasya `stop loglab-monitor`; Erna kirim login -> tunjukkan login tetap jalan & `pending > 0`; Arhasya `start loglab-monitor` | Dalam `<= 30s`, `pending` kembali `0` dan semua event tiba utuh di VM B (**`SC-07`**) |
| **05:30–07:00** | **Erna & Arhasya** | Erna tunjukkan `audit_source_security.sh` (`7/7 PASS`) + `deployment/source/restore_drill.py`; Arhasya tunjukkan bukti model failure `failed` (bukan `normal`), `audit_monitor_security.sh`, & metrik `SLI/SLO` | Bukti hardening, recovery terverifikasi, dan kepatuhan resource `<= 256 MiB` / `<= 768 MiB` |

### B. Kisi-Kisi Pertanyaan Pertahanan Teknis Individu (Wajib Dikuasai Tanpa Saling Menggantikan)

| Topik Defense | Wajib Dijawab oleh **Erna (VM A — Source)** | Wajib Dijawab oleh **Arhasya (VM B — Monitor + Nginx + ML)** |
| --- | --- | --- |
| **1. Arsitektur & Transaksi** | Mengapa `SourceService._record` wajib commit ke `outbox` SQLite sebelum menjawab user dan tidak memanggil HTTP ke Monitor di dalam request login (`EP-02`) | Mengapa `_store_event` wajib commit ke `monitor_events` sebelum mengirim `receipt`, dan mengapa Nginx `stream` dipilih untuk komunikasi lintas host selama dev (`EP-03`/`EP-04`) |
| **2. Privasi & Pseudonim** | Mengapa `LOGLAB_PSEUDONYM_KEY` hanya boleh ada di `/etc/loglab/source.env` VM A dan bagaimana `account_token`/`client_token` dibentuk | Mengapa tabel `monitor_events` tidak pernah menyimpan username/IP asli dan bagaimana `source_status` dipisahkan dari peristiwa login |
| **3. Concurrency & ML Runtime** | Mengapa `uvicorn` Source wajib 1 worker (`--workers` tidak boleh `> 1`) dengan `sender.lock` di `/run/loglab` | Mengapa model ML diekspor menjadi JSON numerik + SHA-256 (`model.json`) tanpa `scikit-learn`/`pickle` di VM B, dan mengapa `MAX_CLOCK_OFFSET_MS = 2000` mencegah *false-normal* |
| **4. Recovery & Reliability** | Bagaimana backoff `1, 2, 4 ... 30s` + jitter `0-20%` serta aturan `4xx -> held` vs `5xx -> retry` bekerja pada `SC-07` | Mengapa `model_unavailable:hash_mismatch` menghasilkan `state='failed'` (`label=None`) bukan `normal`, dan bagaimana `retry-failed` memulihkannya |

### C. Definisi Selesai (DoD) Modul 16 — Final Submission
- **DoD Erna (M16):**
  - [ ] Berhasil mendemokan skenario VM A pada sesi demo live (login, `SC-07` recovery, `audit_source_security.sh`, `restore_drill.py`).
  - [ ] Mampu menjawab seluruh 4 baris pertanyaan teknis kolom **Erna** di atas secara mandiri.
  - [ ] Catatan bukti M08–M16 di `docs/tugas/erna.md` terisi 100% dan catatan defense individu Erna masuk ke `LogLab_M16_Final-Submission/`.
- **DoD Arhasya (M16):**
  - [ ] Berhasil mendemokan skenario VM B pada sesi demo live (dashboard, `SC-06` Rules vs ML, `SC-08`, recovery monitor, `audit_monitor_security.sh`, `SLI/SLO`).
  - [ ] Mampu menjawab seluruh 4 baris pertanyaan teknis kolom **Arhasya** di atas secara mandiri.
  - [ ] Catatan bukti M08–M16 di `docs/tugas/arhasya.md` terisi 100% dan catatan defense individu Arhasya masuk ke `LogLab_M16_Final-Submission/`.
- **DoD Paket Final Tim (`LogLab_M16_Final-Submission/` + `README-FINAL.pdf`):**
  - [ ] Folder `LogLab_M16_Final-Submission/` memuat `README-FINAL.pdf` merujuk tepat ke tag rilis final (`final-candidate` / `v1.1.0`), Lampiran B lengkap (**M01 s.d. M16**), bukti demo yang disanitasi (nol token, nol key, nol password), dan catatan defense kedua anggota.
