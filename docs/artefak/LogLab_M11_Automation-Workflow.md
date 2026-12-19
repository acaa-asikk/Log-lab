# LogLab M11 — Automation Workflow

Pipeline lokal satu perintah: Quality Gate, Deploy ke VM, lalu Smoke Test. Pipeline berhenti seketika (fail-fast) bila ada tes gagal atau checksum model tidak valid, sehingga kode rusak tidak masuk ke service yang aktif.

![Diagram Alur Modul 11](../architecture/assets/learning/m11-automation-pipeline.png)

[Sumber Mermaid](../architecture/assets/learning/m11-automation-pipeline.mmd)

## Bagian VM B Monitor — Arhasya

### 1. Lingkungan

| Item | Nilai |
|---|---|
| Peran | Monitor (VM B) |
| VM | Debian 13, `loglab@172.16.202.22` |
| Repo | `~/LogLab`, cabang `feat/m11-arhasya-automation` |
| Commit yang diuji | `0ffbc7a` |
| Tanggal uji | 2026-12-15 (WIB) |
| Akses Monitor dari host | `https://172.16.202.1:8443` (netsh portproxy, deviasi M09 yang disetujui Juan) |

### 2. Skrip dan target

`scripts/pipeline_monitor.sh` (mode 0755; baris 1 dan 2 adalah `#!/usr/bin/env bash` dan `set -euo pipefail`) dipanggil lewat `make pipeline-monitor`.

| Tahap | Isi | Syarat jalan |
|---|---|---|
| 1. Quality dan Model Checksum Gate | `check_contract.py`; `sha256sum -c model.json.sha256` di `models/baseline-v1`; tes `test_monitor*.py`, `test_ml_pipeline.py`, `test_health_monitor.py` | selalu |
| 2. Deploy ke VM B | `rsync` ke `src/`; di VM B `sha256sum -c model.json.sha256` di `/var/lib/loglab`; `systemctl restart loglab-monitor.service`; jeda `DEPLOY_WAIT` | hanya bila `VM_HOST` diisi |
| 3. Smoke Test | `check_monitor_health.py`; bila `SOURCE_ENV` atau `TOKEN` diisi, `peer_sim source` skenario `SC-01,SC-04`; bila `MONITOR_URL` kosong, `first_check.py --role monitor` | selalu |

### 3. Variabel lingkungan

| Variabel | Fungsi | Nilai pada uji |
|---|---|---|
| `VM_HOST` | tujuan deploy | `loglab@172.16.202.22` |
| `MONITOR_URL` | alamat health dan peer_sim | `https://172.16.202.1:8443` |
| `CA_CERT` | CA untuk verifikasi TLS | `~/loglab-bundle-arhasya/ca.crt` |
| `SOURCE_ENV` | env file sumber untuk peer_sim (rahasia, isinya tidak ditampilkan) | `~/loglab-bundle-arhasya/source/source.env` |
| `TOKEN` | alternatif `SOURCE_ENV` | tidak dipakai |
| `STATE_FILE` | tambahan: melanjutkan stream_id dan sequence peer_sim | `~/loglab-evidence/m09-peer-source-state.json` |
| `DEPLOY_WAIT` | tambahan: jeda detik setelah restart (bawaan 10) | bawaan |

### 4. Run sukses

Perintah (nilai rahasia tidak ditampilkan):

    VM_HOST=loglab@172.16.202.22 \
    MONITOR_URL=https://172.16.202.1:8443 \
    CA_CERT=$HOME/loglab-bundle-arhasya/ca.crt \
    SOURCE_ENV=$HOME/loglab-bundle-arhasya/source/source.env \
    STATE_FILE=$HOME/loglab-evidence/m09-peer-source-state.json \
    make pipeline-monitor 2>&1 | tee ~/loglab-evidence/m11-arhasya-success.log

| Tahap | Hasil |
|---|---|
| 1 | `PASS: contract 1.1.0`; `model.json: OK`; `Ran 13 tests` OK (`test_monitor*.py`); `Ran 5 tests` OK (`test_ml_pipeline.py`); `Ran 5 tests` OK (`test_health_monitor.py`) |
| 2 | `model.json: OK` di `/var/lib/loglab` pada VM B; servis di-restart (ActiveEnterTimestamp 2026-12-15 10:22:38 WIB) |
| 3 | health `"state": "ready"`; `SC-01` dan `SC-04` berstatus `ok` (SC-04 mengirim 12 percobaan gagal); `clock_offset_ms` 49 |
| Akhir | `=== PIPELINE SELESAI ===` dan `EXIT=0` |

### 5. Run gagal (fail-fast)

Satu byte `#` ditambahkan ke `models/baseline-v1/model.json` (`printf '#' >> models/baseline-v1/model.json`), lalu perintah `make pipeline-monitor` yang sama dijalankan dengan log ke `m11-arhasya-fail.log`.

| Pemeriksaan | Hasil |
|---|---|
| Checksum | `model.json: FAILED` dan `sha256sum: WARNING: 1 computed checksum did NOT match` |
| Kode keluar | `make` melaporkan `Error 1` dan `EXIT=2` (make memakai kode 2 untuk resep yang gagal) |
| Berhenti di | Tahap 1; teks `TAHAP 2`, `rsync`, dan `restart` tidak muncul di log (`grep -c` = 0) |
| VM B tidak tersentuh | `ActiveEnterTimestamp` servis sebelum dan sesudah run identik (10:22:38 WIB, `diff` = IDENTIK) |
| Pemulihan | `git checkout -- models/baseline-v1/model.json`; `sha256sum -c model.json.sha256` kembali `model.json: OK`; `git diff` berkas itu kosong; `git status` hanya memuat dua berkas lokal yang tidak di-commit (`demo_send.py`, `test_demo_send.py`) |

### 6. Deviasi dan catatan

1. **Deploy loopback.** Pipeline dijalankan dari dalam VM B dan men-deploy ke VM B sendiri. `sudo` meminta password dan `ssh` tanpa terminal tidak bisa menjawabnya. Untuk bukti dibuat sementara kunci ed25519 loopback dan aturan sudoers sempit `/etc/sudoers.d/loglab-m11` (hanya `systemctl restart loglab-monitor.service` dan perintah `bash -c` pemeriksaan checksum). Bukan `NOPASSWD: ALL`. Keduanya dihapus setelah bukti selesai; verifikasi: `/etc/sudoers.d/` hanya berisi `README`, dan SSH tanpa kunci ditolak (`Permission denied (publickey,password)`).
2. **Tambahan di luar spesifikasi pada skrip:** `cd "$(dirname "$0")/.."` agar jalan dari direktori mana pun, `STATE_FILE`, dan `DEPLOY_WAIT`. Jeda diperlukan karena servis butuh sekitar 8 sampai 10 detik untuk siap setelah restart.
3. **CA dan URL.** `/etc/loglab/ca.crt` hanya terbaca root, sehingga `CA_CERT` memakai `ca.crt` dari bundel. `MONITOR_URL` memakai alamat host karena SAN sertifikat Monitor tidak memuat `127.0.0.1`.
4. **TOKEN.** Sesuai spesifikasi boleh dipakai, tetapi nilainya terlihat di argumen proses. Pengujian memakai `SOURCE_ENV`.
5. **Tes.** Dua tes statis ditambahkan: `test_pipeline_monitor_script_checks_model_sha256_and_uses_strict_mode` dan `test_pipeline_monitor_target_is_registered_in_makefile`. `make test`: `Ran 244 tests`, OK (skipped=1, `nft` tidak tersedia); 244 = 238 tes repo + 6 tes lokal `test_demo_send.py` yang tidak di-commit.
6. **Urutan cabang.** Cabang M11 dibuat dari ujung cabang M10 karena gate memakai `test_health_monitor.py` yang baru ada di M10. Cabang ini di-rebase ke `dev` setelah M10 ter-merge.

### 7. Berkas bukti (di VM B, `~/loglab-evidence/`, tidak di-commit)

`m11-arhasya-success.log`, `m11-arhasya-fail.log`, `m11-arhasya-restart-before.txt`, `m11-arhasya-restart-after.txt`.

## Bagian VM A Source — Erna

Diisi oleh Erna.

## Ekspor PDF

Diekspor bersama Erna setelah bagian Source terisi.
