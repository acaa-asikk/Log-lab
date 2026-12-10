# Peta dokumen

<a href="../README.md"><kbd>README dan gambaran hasil</kbd></a> <a href="tugas/erna.md"><kbd>Erna</kbd></a> <a href="tugas/arhasya.md"><kbd>Arhasya</kbd></a> <a href="architecture/BASELINE.md"><kbd>Aturan bersama</kbd></a>

Untuk mulai bekerja, gunakan README lalu halaman nama sendiri. Daftar berikut dipakai saat kamu ingin melihat alasan atau aturan yang lebih rinci. Setiap panduan anggota juga menautkan bagian yang diperlukan pada langkah terkait.

| Yang dicari | Halaman |
| --- | --- |
| Pembagian tugas Modul 8 s.d. 16 per VM (Erna vs Arhasya) | [Tugas Modul 8–16](tugas/modul-8-16.md) |
| Pengembangan & test mandiri 1 laptop = 1 VM via SSH + Nginx | [Pengembangan Terdistribusi](PENGEMBANGAN-TERDISTRIBUSI.md) |
| Study Case dan 8 skenario uji (`SC-01`..`SC-08`) | [Study Case](STUDY-CASE.md) |
| Aplikasi yang harus bisa diperlihatkan saat selesai | [Contoh hasil di README](../README.md#hasil-aplikasi) |
| Hasil file dan perilaku peran masing-masing | [Hasil Erna](tugas/erna.md#hasil-branch), [hasil Arhasya](tugas/arhasya.md#hasil-branch) |
| Siapa mengerjakan apa dan sudah sampai mana | [Daftar tugas](tugas/index.md) |
| Pengertian proyek, folder/SSH, atau urutan menguji dua VM | [Panduan bersama](tugas/bersama.md) |
| Nilai IP/port, nama env dan cara memeriksa pasangan | [Kesepakatan sederhana](../config/contract.md) / [detail teknis](interface-contracts/index.md) |
| OS, alamat, resource VM dan pembagian file bersama | [Aturan dasar proyek](architecture/BASELINE.md) |
| Tujuan, pengguna dan batas proyek | [PRD](requirements/PRD.md) |
| Detail kebutuhan, state, field dan cara membuktikannya | [Daftar SRS](requirements/srs/index.md) |
| Kontrak request/response serta contoh uji bersama | [Komunikasi aplikasi](interface-contracts/index.md) |
| Diagram sistem, standar kode dan bukti | [Arsitektur](architecture/index.md) |
| Asal dokumen yang digunakan ulang | [Riwayat migrasi](history/index.md) |

PRD menjelaskan hasil yang dituju. SRS menjelaskan aturan teknisnya. Panduan tugas menerjemahkan aturan tersebut menjadi langkah coding dan pemeriksaan. Jika ada perbedaan, catat untuk diperbaiki bersama, karena panduan tidak boleh mengubah aturan secara diam-diam.

Fondasi coding sudah tersedia melalui tag mulai-v1. File aplikasi peran pada gambar/pohon hasil branch masih menjadi target pekerjaan anggota. Hasil tes lama tetap disimpan sebagai riwayat, bukan sebagai bukti bahwa kode repo baru sudah tersedia atau lulus.
