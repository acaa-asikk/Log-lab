# Nginx Reverse Proxy & Port Forwarding Lintas Laptop (`dev-remote`)

Folder ini berisi template konfigurasi Nginx untuk fase pengembangan (`dev`) ketika **VM Source (Erna)** dan **VM Monitor (Arhasya)** berjalan di **laptop berbeda**, tetapi tetap berkomunikasi melalui **HTTPS + Bearer Token + verifikasi CA** layaknya dua microservice.

> **Catatan kontrak:** Jalur `staging` dan `production` untuk acceptance akhir tetap memakai `vmware-host-only` (`172.16.202.21` & `172.16.202.22`) pada satu host integrasi. Profil `dev-remote` hanya dipakai selama fase pengembangan paralel.

## Pilih salah satu mode Nginx

| Mode | File template | Kapan dipakai | Kelebihan |
| --- | --- | --- | --- |
| **TLS Passthrough (`stream`)** *(Disarankan)* | [loglab-monitor-stream.conf.template](loglab-monitor-stream.conf.template) | VM Monitor di Laptop B memakai host-only `172.16.202.22:8443` atau NAT port-forward, dan sertifikat VM B sudah memuat SAN IP/DNS Laptop B | End-to-end TLS tetap di Uvicorn VM B; private key tidak perlu disalin ke host |
| **HTTP Reverse Proxy (`ssl_termination`)** | [loglab-monitor-https.conf.template](loglab-monitor-https.conf.template) | Ingin terminasi TLS di Nginx (mis. pakai domain tunnel / Let's Encrypt / batas payload `client_max_body_size` di proxy) | Nginx bisa memfilter ukuran request, mencatat status proxy, atau meneruskan ke upstream internal |

## Contoh Setup Cepat (Laptop B = Monitor + Nginx `stream`)

1. Buat bundle `dev-remote` (sekali saja untuk pasangan uji):
   ```bash
   python3 scripts/make_lab_bundle.py \
     --out ~/loglab-bundle-remote \
     --profile dev-remote \
     --monitor-url https://<IP_LAN_ATAU_VPN_LAPTOP_B>:8443 \
     --monitor-san IP:<IP_LAN_ATAU_VPN_LAPTOP_B>,DNS:loglab-monitor.internal
   ```
2. Pasang `monitor/` + `ca.crt` di VM B (`LogLab-Monitor-Arhasya`) seperti biasa:
   ```bash
   sudo make setup-monitor LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1
   ```
   *(Atau aktifkan firewall khusus `dev-remote` dengan `LOGLAB_ALLOW_CIDR=<subnet-host-atau-vpn>`.)*
3. Di **Host Laptop B**, aktifkan konfigurasi `stream` dari `loglab-monitor-stream.conf.template` (ganti `server 172.16.202.22:8443;` sesuai IP VM B yang bisa dijangkau host Laptop B), lalu uji:
   ```bash
   sudo nginx -t && sudo systemctl reload nginx
   curl --cacert ~/loglab-bundle-remote/ca.crt https://<IP_LAN_ATAU_VPN_LAPTOP_B>:8443/health
   ```
4. Di **Laptop A (VM Source Erna)**, pastikan adapter VM Source bisa menjangkau IP Laptop B (NAT atau Bridged atau Tailscale), pasang `source/` + `ca.crt` dari bundle, lalu jalankan `sudo make setup-source LOGLAB_BUNDLE=$HOME/bundle LOGLAB_SKIP_FIREWALL=1`.
5. Pastikan NTP aktif di kedua VM (`timedatectl status`) agar selisih jam tidak melebihi batas `MAX_CLOCK_OFFSET_MS = 2000` ms pada `Monitor`.
