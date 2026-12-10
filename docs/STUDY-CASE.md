# Study Case & Skenario Penggunaan LogLab

Dokumen ini merumuskan studi kasus resmi dan 8 skenario uji pasti (`SC-01` s.d. `SC-08`) agar seluruh anggota tim, skrip pengujian, model ML (`F-05`), dan skenario demo akhir memakai acuan yang sama.

## 1. Studi Kasus: *Out-of-Band Login Telemetry & Anomaly Triage*

Sebuah organisasi memiliki **Portal Autentikasi (`Source`, VM A)** yang melayani login pengguna, serta **Layanan Audit & Deteksi Anomali (`Monitor`, VM B)** yang berjalan terpisah.

Empat aturan desain utama yang dibuktikan studi kasus ini:

1. **Login tetap jalan walau analitik mati:** Jika `Monitor` sedang berhenti atau jaringan terputus, user di `Source` tetap bisa login. Catatan login ditahan aman di *outbox* SQLite lokal (`Source`) dan dikirim ulang otomatis saat `Monitor` pulih.
2. **Privasi bawaan (*Privacy by Design*):** Username dan alamat IP client diubah menjadi token pseudonim HMAC di VM Source (`account_token`, `client_token`). Password, bearer token, dan nama asli akun tidak pernah dikirim ke `Monitor`.
3. **Tidak ada label `normal` palsu:** `Monitor` memeriksa kelengkapan data setiap window 60 detik melalui *Quality Gate* (`OPEN`, `STALE`, `INCOMPLETE`, `READY`). Jika data belum lengkap atau file `model.json` rusak/hilang, sistem menolak memberi label `normal` dan menampilkan alasannya secara jujur.
4. **Evaluasi ganda yang bisa dijelaskan (tanpa auto-block):** Pada snapshot berstatus `READY`, `Monitor` membandingkan **Rules statis (`rules-v1`)** dan **Model Logistic Regression (`model.json`)** sebagai bahan keputusan operator di dashboard.

![Alur Study Case SC-01 sampai SC-08 pada LogLab](architecture/assets/learning/study-case-scenarios.png)

[Sumber Mermaid](architecture/assets/learning/study-case-scenarios.mmd).

---

## 2. Delapan Skenario Penggunaan Pasti (`SC-01` s.d. `SC-08`)

### Kelompok A — Skenario Perilaku Login (Window 60 Detik, `login-window-v1`)

| ID | Nama Skenario | Aktivitas Input di Source | Kondisi Fitur Utama | Expected Output di Monitor |
| --- | --- | --- | --- | --- |
| **SC-01** | **Login Harian Normal** | 2 akun demo (`demo-user-01`, `demo-user-02`) login sukses rutin | `failure_count = 0`, `failure_ratio = 0.0` | Quality `READY` · Rules: `normal` · ML: `normal` |
| **SC-02** | **Salah Ketik Manusia (Typo)** | 1 akun salah password 2x lalu login berhasil | `failure_count = 2`, `success_count = 1`, `distinct_accounts = 1` | Quality `READY` · Rules: `normal` (tidak *false alarm*) · ML: `normal` |
| **SC-03** | **Jam Sibuk Banyak Pengguna Sah** | 7 akun berbeda login sukses (diselingi 1 gagal kecil) | `event_count >= 9`, `distinct_accounts >= 7`, `failure_ratio <= 0.2` | Quality `READY` · Rules: `normal` · ML: `normal` |
| **SC-04** | **Brute-Force Satu Akun** | 12 percobaan gagal berturut-turut pada `demo-user-01` | `failure_count = 12`, `distinct_accounts = 1`, `max_consecutive_failures = 12` | Quality `READY` · Rules: `suspicious` (`REPEATED_FAILURES`) · ML: `suspicious` |
| **SC-05** | **Password Spraying (`ACCOUNT_SWEEP`)** | 12 percobaan gagal tersebar ke 6 akun berbeda (`2x` per akun) | `failure_count = 12`, `distinct_accounts = 6` | Quality `READY` · Rules: `suspicious` (`REPEATED_FAILURES`, `ACCOUNT_SWEEP`) · ML: `suspicious` |
| **SC-06** | **Kasus Batas (*Gray Area*: Rules vs ML)** | 8 percobaan gagal berturut-turut tanpa sukses pada 1 akun (di bawah ambang rules `10`) | `failure_count = 8`, `failure_ratio = 1.0`, `max_consecutive_failures = 8` | Quality `READY` · **Rules: `normal`** (karena `< 10`) · **ML: `suspicious`** *(poin demo keunggulan ML)* |

### Kelompok B — Skenario Ketahanan Microservice & Kualitas Data

| ID | Nama Skenario | Kondisi Gangguan | Expected Behavior Sistem |
| --- | --- | --- | --- |
| **SC-07** | **Monitor Mati 60 Detik / Jaringan Putus** | `Monitor` (atau Nginx) dimatikan 60 detik saat ada login baru, atau event yang sama dikirim ulang | `Source` tetap melayani login; event tertahan `pending` di outbox; saat `Monitor` kembali hidup, `Sender` mengirim ulang berurutan dan `Monitor` membalas `stored`/`duplicate` tanpa record ganda |
| **SC-08** | **Data Belum Lengkap atau Model Rusak** | Event berada di window menit berjalan (`OPEN`), heartbeat berhenti `> 20s` (`STALE`), clock skew `> 2s` (`INCOMPLETE`), atau `model.json` rusak (`hash_mismatch`) | Snapshot diberi status kualitas bukan-`READY` (`ineligible`) atau hasil ML berstatus `failed` dengan alasan aman—tidak pernah dilabeli `normal` palsu |

---

## 3. Paket Model ML Baseline (`F-05`)

Paket model offline dilatih dari 6 keluarga skenario di atas (`60` run independen, `360` snapshot, group split `60/20/20` berdasarkan `run_id`, `StandardScaler -> LogisticRegression(C=1, class_weight=balanced, seed=42)`):

- **Lokasi artefak:** [models/baseline-v1/](../models/baseline-v1/) (`model.json`, `model.json.sha256`, `model-manifest.json`, `dataset.csv`, `eval-report.json`).
- **Fixture uji Arhasya:** [tests/fixtures/model-predictions.json](../tests/fixtures/model-predictions.json).
- **Ringkasan evaluasi sintetis (`eval-report.json`, bukan klaim traffic nyata):**
  - **ML (`lr-baseline-1.0.0`, threshold `0.8`):** `F1 suspicious = 1.0`, `Precision = 1.0`, `Effective Recall = 1.0`, `Average Precision = 1.0`, selisih paritas train-vs-runtime = `0.0` (`< 1e-8`).
  - **Rules (`rules-v1`):** `F1 suspicious = 0.96`, `Precision = 1.0`, `Effective Recall = 0.923` (melewatkan kasus batas `SC-06` di bawah ambang 10).
  - **Dummy (kelas mayoritas):** `F1 suspicious = 0.0`, `Accuracy = 0.612`.

---

## 4. Cara Menjalankan Semua Skenario dengan Cepat

- **Arhasya (menguji Monitor VM B sendiri tanpa menunggu VM A):**
  ```bash
  .venv/bin/python -m loglab.peer_sim source \
    --monitor-url https://<IP_VM_B_ATAU_NGINX>:8443 \
    --ca /etc/loglab/ca.crt \
    --env-file /etc/loglab/source.env \
    --scenario all
  ```
  `SC-01`..`SC-06` otomatis dikirim pada stempel waktu window tertutup yang baru saja lewat + heartbeat terkini, sehingga `Monitor` menyegel seluruh 6 skenario menjadi `READY` dan menghitung `rules` + `ML` dalam **~5 detik**.
- **Erna (menguji Source VM A sendiri tanpa menunggu VM B):**
  Jalankan penerima HTTPS lokal `make peer-monitor` (lihat [panduan pengembangan terdistribusi](PENGEMBANGAN-TERDISTRIBUSI.md)), lalu simulasikan gangguan `503` / `429` / `bad_receipt` lewat endpoint `/_sim/fault` untuk memverifikasi `SC-07`.
