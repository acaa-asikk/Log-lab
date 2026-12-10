# Panduan Pengembangan Terdistribusi: 1 Laptop = 1 VM via SSH + Nginx

Sebelumnya, anggota tim kesulitan mengembangkan dan menguji kode karena harus menyalakan **2 VM sekaligus di 1 laptop** (`LogLab-Source-Erna` + `LogLab-Monitor-Arhasya` pada jaringan host-only `172.16.202.0/24`), atau harus saling menunggu VM anggota lain selesai.

Sekarang arsitektur di branch `dev` sudah mendukung **dua cara kerja yang jauh lebih ringan**:
1. **Kerja Mandiri via SSH (`peer_sim`)**: Setiap anggota cukup menyalakan **1 VM miliknya saja** di laptop sendiri, remote lewat SSH, lalu langsung menguji service nyatanya via HTTPS menggunakan simulator lawan (`peer_sim`).
2. **Integrasi Lintas 2 Laptop via HTTPS + Nginx (`dev-remote`)**: Jika kedua anggota ingin menghubungkan VM A (Laptop Erna) ke VM B (Laptop Arhasya) langsung sebagai 2 microservice via HTTPS, cukup pakai profil `dev-remote` + Nginx reverse proxy/port forwarding.

> **Penting:** Untuk ujian/demo final (`staging` dan `production` di Modul 15–16), profil resmi tetap `vmware-host-only` (`172.16.202.21` dan `172.16.202.22`). Semua penambahan di dokumen ini **tidak mengubah** kontrak produksi `1.1.0`.

![Alur kerja 1 laptop 1 VM via SSH dan Nginx dev-remote](architecture/assets/learning/dev-remote-nginx.png)

[Sumber Mermaid](architecture/assets/learning/dev-remote-nginx.mmd).

---

## 1. Workflow Erna (Hanya Nyalakan VM A Source di Laptop Erna)

Erna cukup menyalakan 1 VM (`LogLab-Source-Erna`) di VMware laptopnya dan masuk via SSH. Untuk menguji pengiriman event HTTPS (`loglab-source.service`) tanpa menunggu VM B Arhasya:

### Langkah cepat uji mandiri Erna
1. Di host laptop Erna (atau terminal kedua di VM A dengan port `9443`), jalankan **Monitor HTTPS Simulator** (`peer_sim monitor`):
   ```bash
   cd ~/LogLab
   .venv/bin/python -m loglab.peer_sim monitor \
     --host 0.0.0.0 --port 9443 \
     --auto-tls-dir ~/loglab-peer-tls \
     --token <LOGLAB_SOURCE_TOKEN_YANG_SAMA_DENGAN_SOURCE_ENV>
   ```
   Perintah ini otomatis membuat sertifikat CA sementara di `~/loglab-peer-tls/ca.crt` dan menjalankan server HTTPS FastAPI nyata.
2. Karena `loglab-source.service` memakai `PrivateTmp=true` dan `ProtectHome=read-only`, **jangan** arahkan `LOGLAB_CA_BUNDLE` ke `/tmp/...`. Salin `ca.crt` simulator ke `/etc/loglab/peer-ca.crt` (izin `0644`):
   ```bash
   sudo install -m 0644 -o root -g loglab-svc ~/loglab-peer-tls/ca.crt /etc/loglab/peer-ca.crt
   ```
   Lalu di `/etc/loglab/source.env` (mode `LOGLAB_NETWORK_PROFILE=dev-remote`), atur:
   - `LOGLAB_CA_BUNDLE=/etc/loglab/peer-ca.crt` (atau `/etc/loglab/ca.crt` jika `peer_sim` memakai `--cert`/`--key` dari bundle yang sama)
   - `LOGLAB_MONITOR_URL=https://127.0.0.1:9443` (jika `peer_sim` di VM A) atau `https://<IP_HOST_ERNA>:9443` (jika `peer_sim` di laptop host Erna; pastikan IP host masuk `--san`)
3. Jalankan `sudo systemctl restart loglab-source`, lalu login melalui `https://<IP_VM_A>:8443/login`!
4. Cek apakah event benar-benar sampai ke `peer_sim monitor`:
   ```bash
   curl -s --cacert ~/loglab-peer-tls/ca.crt https://127.0.0.1:9443/_sim/summary
   ```
5. **Simulasi Monitor Mati (`SC-07`) atau Receipt Salah tanpa mematikan VM lain:**
   ```bash
   # Simulasikan Monitor mati (HTTP 503) untuk melihat antrean outbox + retry Source:
   curl -s --cacert ~/loglab-peer-tls/ca.crt \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"mode":"down_503"}' \
     https://127.0.0.1:9443/_sim/fault

   # Kembalikan normal dan lihat semua event pending otomatis terkirim:
   curl -s --cacert ~/loglab-peer-tls/ca.crt \
     -H "Authorization: Bearer <TOKEN>" \
     -H "Content-Type: application/json" \
     -d '{"mode":"normal"}' \
     https://127.0.0.1:9443/_sim/fault
   ```

---

## 2. Workflow Arhasya (Hanya Nyalakan VM B Monitor di Laptop Arhasya)

Arhasya cukup menyalakan 1 VM (`LogLab-Monitor-Arhasya`) di VMware laptopnya dan masuk via SSH. Untuk mengisi database Monitor dengan 8 skenario lengkap (`SC-01`..`SC-08`) atau melakukan uji beban (`SLI/SLO`) via HTTPS nyata tanpa menunggu VM A Erna:

### Langkah cepat uji mandiri Arhasya
1. Pastikan paket model baseline sudah terpasang di `/var/lib/loglab/model.json` dan `.sha256` (otomatis dipasang oleh `sudo make setup-monitor` jika file belum ada, atau salin dari `models/baseline-v1/`).
2. Dari terminal laptop Arhasya atau di dalam VM B, kirim seluruh skenario Study Case (`SC-01`..`SC-08`) via HTTPS:
   ```bash
   .venv/bin/python -m loglab.peer_sim source \
     --monitor-url https://<IP_VM_B_ATAU_NGINX>:8443 \
     --ca /path/ke/ca.crt \
     --token <LOGLAB_SOURCE_TOKEN_MONITOR> \
     --state-file /tmp/peer-source-state.json \
     --scenario all
   ```
3. Tunggu **5 detik**, lalu buka dashboard Monitor `https://<IP_VM_B_ATAU_NGINX>:8443/snapshots` dan login sebagai `operator`. Seluruh `SC-01`..`SC-06` langsung terlihat sebagai `READY` lengkap dengan perbandingan skor **Rules (`rules-v1`)** vs **ML (`lr-baseline-1.0.0`)**, sedangkan `SC-08` tetap `OPEN` (`ineligible`)!
4. Untuk mengukur **SLI/SLO & beban uji (Modul 14)** sebanyak 100 event pada laju 5 event/detik:
   ```bash
   .venv/bin/python -m loglab.peer_sim source \
     --monitor-url https://<IP_VM_B_ATAU_NGINX>:8443 \
     --ca /path/ke/ca.crt \
     --token <LOGLAB_SOURCE_TOKEN_MONITOR> \
     --state-file /tmp/peer-source-state.json \
     --load-count 100 --rps 5
   ```

---

## 3. Menghubungkan VM A (Laptop Erna) ke VM B (Laptop Arhasya) via Nginx (`dev-remote`)

Saat kedua anggota ingin menguji komunikasi VM A ke VM B lintas dua laptop yang berbeda:

1. **Buat bundle `dev-remote` sekali saja** (mis. oleh Integrator atau Arhasya):
   ```bash
   python3 scripts/make_lab_bundle.py \
     --out ~/loglab-bundle-remote \
     --profile dev-remote \
     --monitor-url https://<IP_LAPTOP_B_ATAU_VPN>:8443 \
     --monitor-san IP:<IP_LAPTOP_B_ATAU_VPN>,DNS:loglab-monitor.internal
   ```
2. **Di Laptop B (Arhasya):**
   - Pasang `monitor/` + `ca.crt` ke VM B dengan `sudo make setup-monitor LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1` (atau beri `LOGLAB_ALLOW_CIDR=<subnet>`).
   - Pasang Nginx di host Laptop B menggunakan template [deployment/nginx/loglab-monitor-stream.conf.template](../deployment/nginx/loglab-monitor-stream.conf.template) untuk meneruskan port `:8443` ke VM B (`172.16.202.22:8443`). Lihat panduan rinci di [deployment/nginx/README.md](../deployment/nginx/README.md).
3. **Di Laptop A (Erna):**
   - Pastikan adapter VM A bisa menjangkau IP Laptop B (NAT / Bridged / Tailscale).
   - Salin `source/` + `ca.crt` dari bundle ke VM A, lalu jalankan `sudo make setup-source LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1`.
4. **Pastikan NTP aktif di kedua VM** (`timedatectl set-ntp true`) agar selisih jam `< 2000 ms` (`MAX_CLOCK_OFFSET_MS`). Jika selisih jam `> 2 detik`, Monitor akan menandai snapshot sebagai `INCOMPLETE (clock_offset_exceeded)`.
5. **Cara cepat memperbarui kode di VM dev lewat SSH (tanpa git push/pull berulang):**
   Karena `.venv` memakai *editable install* (`pip install -e .`), cukup jalankan dari laptop masing-masing:
   ```bash
   make dev-sync VM_HOST=loglab@<IP_VM_KAMU> ROLE=source   # atau ROLE=monitor
   ```
