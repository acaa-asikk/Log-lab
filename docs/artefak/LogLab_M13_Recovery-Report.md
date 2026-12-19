# LogLab M13 — Failure Simulation & Recovery

Menutup temuan M08 untuk Monitor: CLI pemulihan `retry-failed`, drill model korup terisolasi, simulasi F-M1 (model korup nyata di service) dan F-M2 (backup dan restore drill).

## Bagian VM A Source — Erna

Diisi oleh Erna.

## Bagian VM B Monitor — Arhasya

### 1. Lingkungan

| Item | Nilai |
|---|---|
| Peran | Monitor (VM B) |
| VM | Debian 13, `loglab@172.16.202.22` |
| Repo | `~/LogLab`, cabang `feat/m13-arhasya-recovery` |
| Commit kode | `b26a35c` |
| Tanggal uji | 2026-12-19 (WIB) |

### 2. Perubahan kode

- `src/loglab/model.py`: fungsi `main()` dan subcommand `retry-failed --db <path> --model <path>`. Perintah memuat model, memanggil `retry_failed` lalu `infer_pending`, dan mencetak `retry_failed_ok reset=<N> inferred=<M>`.
- `tests/test_model.py`: `test_cli_retry_failed_recovers_after_model_restored`.
- `scripts/drill_monitor_model_failure.sh`: tiga fase di `mktemp -d` (sehat, 1 byte diubah, dipulihkan); DB aktif `/var/lib/loglab/monitor.sqlite3` tidak disentuh.

Perilaku yang perlu dicatat: hasil `failed` saat model tidak valid disimpan dengan `model_hash = unavailable`. `retry_failed` hanya mereset baris dengan hash model sehat, sehingga `reset=0`. Pemulihan terjadi karena `infer_pending` membuat baris baru untuk hash model sehat. Baris `failed` lama tetap ada sebagai riwayat.

### 3. Hasil tes dan drill

| Pemeriksaan | Hasil |
|---|---|
| `make check-contract` | PASS, kontrak 1.1.0 |
| `make test` | 246 tes OK, skipped=1 |
| `bash scripts/drill_monitor_model_failure.sh` | `HASIL: LULUS`, EXIT=0 (log `m13-arhasya-script.log`) |

### 4. F-M1: model korup nyata (hash_mismatch)

Kondisi awal: `loglab-monitor.service` aktif, `sha256sum -c model.json.sha256` menghasilkan `OK`, `"threshold": 0.8`. Model asli dicadangkan ke `/var/backups/loglab/model.json.bak` (hash identik).

| Waktu (WIB, 2026-12-19) | Kejadian |
|---|---|
| sekitar 11:25 | `threshold` diubah 0.8 menjadi 0.8001 tanpa mengubah `.sha256`; `sha256sum -c` menjadi `FAILED` |
| 11:25:54 | Service di-restart (T0) |
| sekitar 11:26 | `peer_sim source --scenario SC-04` (12 gagal berturut-turut, window 04:21Z) |
| 11:26:41 | Siklus analisis `sealed=1 rules=1 ml=1`: revisi 1 READY |
| 11:27:01 | Revisi 2 terbentuk, STALE `heartbeat_stale` (Source simulasi berhenti mengirim heartbeat) |
| 11:34:04 sampai 11:34:09 | Model dipulihkan lalu service di-restart (T2); sekitar 8 menit 15 detik dari T0 |

Evidence gagal: revisi 1 berisi `ml failed model_unavailable:hash_mismatch` tanpa label `normal`, sedangkan `rules` tetap `suspicious` (`REPEATED_FAILURES`). Di DB: `(1, 'ml', 'failed', None, 'model_unavailable:hash_mismatch', 'unavailable')`. Screenshot `m13-01-failed.png` diambil dari halaman detail revisi 1 (tidak di-commit). Halaman daftar Snapshot hanya menampilkan revisi terbaru per window (revisi 2, `ineligible`), jadi bukti kegagalan ada di halaman detail.

Langkah recovery:

    sudo cp -p /var/backups/loglab/model.json.bak /var/lib/loglab/model.json
    sudo chown loglab-svc:loglab-svc /var/lib/loglab/model.json
    sudo chmod 0640 /var/lib/loglab/model.json
    sudo bash -c 'cd /var/lib/loglab && sha256sum -c model.json.sha256'
    sudo -u loglab-svc env PYTHONPATH=src .venv/bin/python -m loglab.model retry-failed --db /var/lib/loglab/monitor.sqlite3 --model /var/lib/loglab/model.json
    sudo systemctl restart loglab-monitor.service

Verifikasi: `model.json: OK`; CLI mencetak `retry_failed_ok reset=0 inferred=2`; service `active`. Revisi 1 kini punya hasil `ml succeeded suspicious` (reason `predicted`, hash model `f629e1005311`) di samping baris `failed` lama. Screenshot `m13-02-recovered.png` menampilkan `lr-baseline-1.0.0`, `suspicious skor 0.9891 (predicted)`, dan baris `failed` riwayat.

### 5. F-M2: backup dan restore drill

`sudo systemctl start loglab-monitor-backup.service` selesai `Result=success`, `ExecMainStatus=0`; `daily.sqlite3` terbarui pukul 11:37. `deployment/monitor/restore_drill.py` (log `m13-arhasya-fm2.log`):

| Pemeriksaan | Hasil |
|---|---|
| `integrity_check` | ok |
| `foreign_key_check` | bersih |
| sequence ganda | 0 |
| schema version | 1 |
| `monitor_events`, `snapshots`, `analysis_results` | aktif 118, 118, 354; backup 118, 118, 354 |
| Hasil | `HASIL: LULUS` |

### 6. Temuan dan perbaikan

1. Temuan M08 (CLI pemulihan model Monitor) ditutup oleh `retry-failed` beserta tes dan drill.
2. `reset=0` pada pemulihan `hash_mismatch` adalah perilaku yang benar menurut desain, tetapi dapat membingungkan pembaca log. Perbaikan yang diusulkan: jelaskan di runbook bahwa pemulihan ditandai `inferred`, bukan `reset`.
3. Daftar Snapshot hanya memperlihatkan revisi terbaru, sehingga hasil `failed` pada revisi lama tidak terlihat di daftar. Perbaikan yang diusulkan: tampilkan ringkasan revisi sebelumnya atau tautan langsung di daftar.
