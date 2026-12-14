
## Baseline VM B Monitor & ML

- Commit dev yang diuji: d89e04264635f93e57fc2ba7f901bb386533d69e
- Python VM B: Python 3.13.5
- OS: Debian 13
- model_version: lr-baseline-1.0.0
- SHA-256 model.json: f629e10053119f6b4cf780195c204956e973cdd28755dc4efc5506e4a861e040 (sha256sum -c: OK)

### Tabel traceability Monitor dan ML

| Req ID | Deskripsi Singkat | Berkas dan Simbol Kode | File Tes Terkait | Status Baseline M08 |
| --- | --- | --- | --- | --- |
| EP-03/EP-04 | Penerimaan event, idempotensi duplikat/konflik, source status | src/loglab/monitor_app.py (_store_event, _store_status) | tests/test_monitor_app.py | Implementasi ada; diuji lokal |
| AA-01..AA-05 | Segel window 60s, 7 fitur, quality gate OPEN/STALE/INCOMPLETE/READY, rules-v1 | src/loglab/features.py (compute_features), src/loglab/analysis.py (seal_due_snapshots, evaluate_quality, apply_rules) | tests/test_features.py, tests/test_analysis.py | Implementasi ada; diuji lokal |
| ML-01..ML-06 | Loader SHA-256, inferensi model.json, fail-closed, pipeline F-05 | src/loglab/model.py (load_model, predict, infer_pending), src/loglab/training.py | tests/test_model.py, tests/test_ml_pipeline.py | Paket lr-baseline-1.0.0 siap; belum diuji di VM B |
| UI-01..UI-05 | Console operator, sesi, CSRF, escaping, header keamanan | src/loglab/console.py (Console, register_console) | tests/test_console.py | Implementasi ada; belum diuji via Nginx VM B |

### Temuan backlog Monitor

1. (Major, target M09) deployment/monitor/setup.sh, pembacaan /var/lib/loglab/model.json, dan akses via Nginx dev-remote belum diverifikasi langsung di VM B Debian 13.
2. (Minor, target M10) analysis_loop pada src/loglab/monitor_app.py belum mencatat durasi milidetik (duration_ms, sealed, rules, ml) untuk observabilitas.
3. (Minor, target M13/M14) Belum ada CLI pemulihan retry-failed (loglab.model), skrip simulasi model korup (drill_monitor_model_failure.sh), dan skrip SLI/SLO (measure_monitor_slo.py).

---

## Baseline VM A Source

- Commit dev yang diuji: `4ebc7d7906c1455477a58f0a51ca5a98235e4c10` (`4ebc7d7`)
- Python VM A: Python 3.13.5
- OS: Debian 13 (`trixie`)
- Hasil Gate Baseline: `make check-contract` (`PASS: contract 1.1.0`), `make first-check ROLE=source` (`PASS fondasi source`), `make test` (`Ran 227 tests in 11.642s — OK (skipped=1)`)

### Tabel traceability Source

| Req ID | Deskripsi Singkat | Berkas dan Simbol Kode | File Tes Terkait | Status Baseline M08 |
| --- | --- | --- | --- | --- |
| EP-01 | Pengumpulan log autentikasi SSH/Linux & pembentukan event terstruktur (pseudonymize, digest) | `src/loglab/source_collector.py`, `src/loglab/events.py` | `tests/test_source.py`, `tests/test_events.py` | Implementasi ada; lulus uji unit & kontrak |
| EP-02 | Penyimpanan spool lokal SQLite & pengiriman batch HTTPS + retry/backoff idempoten | `src/loglab/source_app.py`, `src/loglab/sender.py` | `tests/test_source.py`, `tests/test_sender.py` | Implementasi ada; diuji lokal via simulator |
| EP-04 | Pelaporan heartbeat / source status ke endpoint `/api/v1/source-status` | `src/loglab/sender.py`, `src/loglab/source_app.py` | `tests/test_sender.py`, `tests/test_contract_routes.py` | Implementasi ada; lulus uji kontrak |
| OP-01/OP-02 | Unit systemd `loglab-source.service`, hardening, firewall nftables & setup script | `deployment/source/setup.sh`, `deployment/source/loglab-source.service`, `deployment/source/nftables.conf` | `tests/test_deployment_source.py` | Sintaks & kontrak lulus (`nft` runtime belum diuji di VM A) |

### Temuan backlog Source

1. **(Major, target M09)** Eksekusi `deployment/source/setup.sh`, pemasangan `loglab-source.service`, dan pengiriman HTTPS nyata ke simulator `peer-monitor` (`make peer-monitor`) belum diverifikasi langsung di VM A Debian 13.
2. **(Minor, target M10)** Belum ada script dan endpoint/probe observabilitas health & metrik antrean spool Source (`scripts/check_source_health.py` / `tests/test_health_source.py`).
3. **(Minor, target M11)** Target otomasi lokal `pipeline-source` pada `Makefile` belum ditambahkan untuk menjalankan build, test, dan deployment check dalam satu perintah.
4. **(Minor, target M12–M14)** Verifikasi firewall `nftables` live sebagai root, skenario simulasi gangguan jaringan/spool recovery (M13), serta pengukuran SLI/SLO Source (`tests/test_slo_source.py`, M14) belum diimplementasikan.
