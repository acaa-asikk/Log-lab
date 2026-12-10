# Daftar tugas tim

<a href="../../README.md"><kbd>README</kbd></a> <a href="erna.md"><kbd>Erna</kbd></a> <a href="arhasya.md"><kbd>Arhasya</kbd></a> <a href="modul-8-16.md"><kbd>Tugas Modul 8–16</kbd></a> <a href="../PENGEMBANGAN-TERDISTRIBUSI.md"><kbd>1 Laptop = 1 VM (SSH/Nginx)</kbd></a> <a href="../STUDY-CASE.md"><kbd>Study Case</kbd></a> <a href="../architecture/BASELINE.md"><kbd>Aturan bersama</kbd></a>

> **Pembaruan Fase Lanjut (Modul 8 s.d. Modul 16):**  
> Pembagian tugas spesifik Erna (VM A) dan Arhasya (VM B) untuk **Modul 8 sampai Modul 16**—termasuk cara kerja mandiri via SSH menggunakan `peer_sim` dan Nginx tanpa saling menunggu—tercatat lengkap di [docs/tugas/modul-8-16.md](modul-8-16.md).

Pembagian nama sudah ditetapkan: **Erna menangani VM A Source**, **Arhasya menangani VM B Monitor**. Integrator adalah pemilik repo/pemimpin tim; nama penanggung jawab integrasi belum diisi. Nama Erna dan Arhasya adalah samaran kerja yang disetujui pemilik. Task ID adalah nomor pekerjaan; ID EP/AA/ML/UI/OP adalah rujukan requirement, bukan task yang berbeda.

Jika baru belajar software engineering, mulai dari [dasar proyek](bersama.md#kenali-aplikasi-yang-dibangun), lalu baca [folder kerja](bersama.md#folder-dan-terminal), lalu [Erna](erna.md) atau [Arhasya](arhasya.md). Untuk urutan merge dan acceptance, baca [integrasi](bersama.md#menyatukan-pekerjaan). Pembagian di bawah menjadi panduan kerja. Status instalasi baru diperbarui setelah anggota menjalankannya dan mencatat hasilnya.

## Cara memakai daftar ini

Satu baris berarti satu hasil kerja yang harus bisa diperiksa. Kolom Menunggu hasil menunjukkan hasil yang perlu tersedia lebih dahulu. Contohnya, E-04 menunggu E-03 karena sender membutuhkan event yang sudah dibuat oleh login/outbox. Status “Belum” berarti belum ada bukti penyelesaian task, bukan berarti anggota pasti belum membaca panduan.

Kerjakan satu task dari panduan peran. Setelah hasil dan tesnya dapat diperiksa, ajukan PR kecil. Catat hasil aktual sebelum memperbarui status. Jika task masih membutuhkan hasil orang lain, gunakan blocked dan sebutkan dependensinya; jika tes berjalan tetapi salah, gunakan fail.

![Perjalanan tim sampai dua VM diuji](../architecture/assets/learning/integration-journey.png)

[Sumber Mermaid](../architecture/assets/learning/integration-journey.mmd).

## Siapa mengerjakan apa dan sudah sampai mana

| ID | Orang | Hasil yang harus ada | Menunggu hasil | Sudah sampai mana |
| --- | --- | --- | --- | --- |
| F-01 | Penanggung jawab repo | Tujuan/aturan tugas awal, parameter dan rujukan SRS tersedia | Inventaris | Siap untuk tugas awal; usulan SRS terpisah tetap ditandai |
| F-02 | Penanggung jawab repo + tim | ISO/hash resmi, lock, helper event dan contoh JSON tersedia | F-01 | Siap untuk coding; secret/CA final saat deployment |
| F-03 | Penanggung jawab repo | Helper bersama, environment, tes dan receiver simulasi | F-02 | Tersedia dan diuji pada Python 3.13 |
| F-04 | Penanggung jawab repo | Titik awal coding mulai-v1 dan command panduan tersedia | F-03 | Siap mulai lokal; akses push tiap akun dan VM diperiksa saat dipakai |
| F-05 | Penanggung jawab repo | Latih/evaluasi model; serahkan paket/hash dan contoh prediksi | F-02 + R-04 diterima | Tersedia di `dev`: `dataset.py`, `training.py`, `models/baseline-v1/` (`model.json` + `.sha256` + `model-manifest.json`), serta `tests/fixtures/model-predictions.json`; tes `test_ml_pipeline.py` lulus |
| E-01 | Erna | Catatan resource laptop dan rencana VM Source | F-01 | Belum; bisa mulai |
| E-02 | Erna | Guest Debian, jaringan, akses host dan workspace Git sesuai panduan | F-04 | Belum; fondasi tersedia |
| E-03 | Erna | Kode login/outbox + unit tests dan PR pertama | E-02 | Kode dan tes masuk (PR #1); belum diverifikasi di VM |
| E-04 | Erna | Kode sender/status + tests retry/receipt, memakai receiver uji | E-03 | Belum |
| E-05 | Erna | Deployment Source, reboot/backup/restore dan PR konfigurasi | E-04 | Belum |
| E-06 | Erna | Ringkasan bukti peran sebelum integrasi | E-05 | Belum |
| R-01 | Arhasya | Catatan resource laptop dan rencana VM Monitor | F-01 | Belum; bisa mulai |
| R-02 | Arhasya | Guest Debian, jaringan, akses host dan workspace Git sesuai panduan | F-04 | Belum; fondasi tersedia |
| R-03 | Arhasya | Kode ingest/status dan tests validasi/receipt/konflik | R-02 | Kode dan tes masuk (PR #2); belum diuji dengan Source asli |
| R-04 | Arhasya | Kode fitur, window/kualitas/revisi dan rules beserta tes | R-03 | Kode dan tes masuk (PR #2); `features.py` menunggu review integrator sebelum F-05 |
| R-05 | Arhasya | Kode inferensi/runtime model dan dashboard beserta tes | R-04 + F-05 | Loader/console dan tes masuk (PR #2); paket model belum ada (menunggu F-05) |
| R-06 | Arhasya | Deployment Monitor, reboot/backup/restore dan PR konfigurasi | R-05 | Skrip, unit, firewall dan tes konfigurasi masuk (PR #2); belum dijalankan di VM |
| R-07 | Arhasya | Ringkasan bukti peran sebelum integrasi | R-06 | Belum |
| I-01 | Seluruh tim | Audit PR yang sudah masuk; merge sisanya dan catat commit integrasi | E-06/R-07 | Belum |
| I-02 | Seluruh tim | Dua peran dari commit yang sama diuji pada satu host Windows 11 | I-01 | Belum |
| I-03 | Seluruh tim | Hasil acceptance, tag jika lulus, serta sumber/PDF artefak Modul 5 | I-02 | Belum |
| I-04 | Seluruh tim | Baseline container Modul 7: image, compose, perintah build/run, bukti service, dan catatan masalah (`docs/KONTAINER.md`) | F-03 | Build, run, dan e2e laptop lulus; belum diuji di VM |
| M08–M16 | Erna (VM A) + Arhasya (VM B) | Pekerjaan spesifik per modul (Baseline Review s.d. Defense) dengan uji mandiri via SSH (`peer_sim` & Nginx `dev-remote`) | Baseline M07 & F-05 | Lihat [docs/tugas/modul-8-16.md](modul-8-16.md) |

E-01/R-01 dapat dikerjakan sambil Fase fondasi berjalan: membaca panduan dan mencatat prasyarat tidak memerlukan installer. E-02/R-02 memakai tag mulai-v1 yang sudah menyiapkan fondasi. Erna dan Arhasya menulis kode serta memasang VM perannya. Setiap task dapat diajukan sebagai PR kecil; jangan menahan seluruh pekerjaan sampai semua task peran selesai.

## Kapan tugas boleh dianggap selesai

Sebuah task selesai bila output ada, pemeriksaan yang disebut pada panduan peran sudah dijalankan, hasil aktual ditulis, dan reviewer menyetujui. Jika belum lulus, catat pesan error aman, kondisi awal, langkah yang dicoba, dampak dan langkah selanjutnya. Command tanpa output atau checklist yang dicentang tanpa bukti tidak cukup.

Sumber bukti privat disimpan di luar Git. Ringkasan aman memakai case ID, requirement, commit, versi OS/runtime, langkah, expected/actual, status, dan reviewer. Screenshot VMware harus benar-benar dari layar VMware. Screenshot host/SSH, diagram, dan log bukan screenshot VM.

## Cara mengumpulkan pekerjaan

Panduan online sudah dapat dipakai untuk mulai. PDF peran dapat diekspor dari Markdown yang sama setelah format pengumpulan diperlukan; PDF tidak menghalangi coding awal. Sumber tetap diedit di repo. PDF Modul 5 baru dibuat setelah kontribusi, konflik/resolusi nyata atau latihan berlabel, dan integrasi benar-benar tercatat. Nama tim/NIM tidak ditebak.

## Bedakan penyerahan pekerjaan sendiri dan uji bersama

E-06 dan R-07 hanya menunggu hasil coding/tes/deployment peran. Setelah keduanya diserahkan, integrator melakukan I-01 dan tim menjalankan I-02. Erna/Arhasya ikut I-02 sebagai pekerjaan bersama. Penyerahan peran tidak menunggu I-02, sehingga urutan dependensi dapat dijalankan tanpa berputar. PR fitur R-04 tetap dapat masuk lebih awal untuk memungkinkan training F-05.

Kontrak untuk manusia ada di [config/contract.md](../../config/contract.md). Helper, fixture dan lock awal sudah tersedia; F-05 tetap menunggu ekstraktor fitur R-04. Aplikasi peran, setup service dan acceptance dua VM tidak ditandai selesai oleh hasil tes fondasi.
