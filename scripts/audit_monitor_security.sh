#!/usr/bin/env bash
# Audit keamanan Monitor (VM B): 8 kontrol K-M1..K-M8.
# Jalankan: sudo bash scripts/audit_monitor_security.sh
# Keluar 0 hanya bila semua kontrol [PASS].
set -uo pipefail

cd "$(dirname "$0")/.."

if [ "$(id -u)" -ne 0 ]; then
    echo "Jalankan dengan sudo: sudo bash scripts/audit_monitor_security.sh" >&2
    exit 2
fi

PASS=0
FAIL=0
ok()  { echo "[PASS] $1"; PASS=$((PASS + 1)); }
bad() { echo "[FAIL] $1"; FAIL=$((FAIL + 1)); }

# K-M1: hanya port 22 dan 8443 yang listening (TCP dan UDP)
ports="$(ss -H -lntu | awk '{n = split($5, a, ":"); print a[n]}' | sort -un | tr '\n' ' ')"
if [ "$ports" = "22 8443 " ]; then
    ok "K-M1 listening port hanya 22 dan 8443"
else
    bad "K-M1 port listening: ${ports:-kosong} (seharusnya hanya 22 8443)"
fi

# K-M2: proses monitor berjalan sebagai loglab-svc
procs="$(ps -eo user:32=,args= | awk '/loglab\.monitor_main:app/ && !/awk/ {print $1}' | sort -u | tr '\n' ' ')"
if [ "$procs" = "loglab-svc " ]; then
    ok "K-M2 loglab.monitor_main:app berjalan sebagai loglab-svc"
else
    bad "K-M2 pemilik proses monitor: ${procs:-tidak ada} (seharusnya loglab-svc)"
fi

# K-M3: izin file privat persis (mode pemilik:grup)
k3_bad=""
for item in \
    "/etc/loglab|750 root:loglab-svc" \
    "/etc/loglab/monitor.env|600 root:root" \
    "/etc/loglab/tls.key|640 root:loglab-svc" \
    "/var/lib/loglab|700 loglab-svc:loglab-svc" \
    "/var/backups/loglab|700 loglab-svc:loglab-svc" \
    "/var/lib/loglab/model.json|640 loglab-svc:loglab-svc" \
    "/var/lib/loglab/model.json.sha256|640 loglab-svc:loglab-svc"; do
    path="${item%%|*}"
    want="${item#*|}"
    got="$(stat -c '%a %U:%G' "$path" 2>/dev/null || echo TIDAK_ADA)"
    [ "$got" = "$want" ] || k3_bad="${k3_bad} ${path}(${got})"
done
if [ -z "$k3_bad" ]; then
    ok "K-M3 izin file privat persis"
else
    bad "K-M3 izin tidak sesuai:${k3_bad}"
fi

# K-M4: kunci privat CA tidak ada di Monitor
if [ ! -e /etc/loglab/ca.key ]; then
    ok "K-M4 /etc/loglab/ca.key tidak ada"
else
    bad "K-M4 /etc/loglab/ca.key ada di Monitor"
fi

# K-M5: akun layanan tidak bisa membaca ~/.ssh milik loglab
if runuser -u loglab-svc -- ls /home/loglab/.ssh >/dev/null 2>&1; then
    bad "K-M5 loglab-svc bisa membaca /home/loglab/.ssh"
else
    ok "K-M5 loglab-svc tidak bisa membaca /home/loglab/.ssh"
fi

# K-M6: firewall default-deny; port 22 tidak terbuka untuk semua dan tidak untuk IP Source
k6_bad=""
if ! command -v nft >/dev/null 2>&1; then
    k6_bad=" nft tidak terpasang"
elif ! nft list table inet loglab_monitor >/dev/null 2>&1; then
    k6_bad=" table inet loglab_monitor tidak ada"
else
    nft list chain inet loglab_monitor input 2>/dev/null | grep -q "policy drop" || k6_bad="${k6_bad} input bukan policy drop"
    nft list chain inet loglab_monitor forward 2>/dev/null | grep -q "policy drop" || k6_bad="${k6_bad} forward bukan policy drop"
    ssh_rules="$(nft list chain inet loglab_monitor input 2>/dev/null | grep -E 'dport (22([^0-9]|$)|\{[^}]*[ ,{]22[ ,}])' || true)"
    if [ -z "$ssh_rules" ]; then
        k6_bad="${k6_bad} tidak ada rule port 22"
    else
        if echo "$ssh_rules" | grep -qv "saddr"; then
            k6_bad="${k6_bad} rule port 22 tanpa saddr"
        fi
        if echo "$ssh_rules" | grep -qE '0\.0\.0\.0/0|172\.16\.202\.21'; then
            k6_bad="${k6_bad} port 22 terbuka untuk 0.0.0.0/0 atau IP Source"
        fi
    fi
fi
if [ -z "$k6_bad" ]; then
    ok "K-M6 firewall default-deny, port 22 hanya dari host"
else
    bad "K-M6${k6_bad}"
fi

# K-M7: header keamanan console (nama DNS dari SAN, diarahkan ke 127.0.0.1)
hdr="$(curl -s -D - -o /dev/null --max-time 10 --cacert /etc/loglab/ca.crt --resolve loglab-monitor.internal:8443:127.0.0.1 https://loglab-monitor.internal:8443/login 2>/dev/null | tr -d '\r')"
k7_bad=""
echo "$hdr" | grep -qi '^content-security-policy:' || k7_bad="${k7_bad} Content-Security-Policy"
echo "$hdr" | grep -qiE '^cache-control:.*no-store' || k7_bad="${k7_bad} Cache-Control:no-store"
echo "$hdr" | grep -qiE '^x-content-type-options:.*nosniff' || k7_bad="${k7_bad} X-Content-Type-Options:nosniff"
if [ -z "$k7_bad" ]; then
    ok "K-M7 header CSP, Cache-Control no-store, X-Content-Type-Options nosniff"
else
    bad "K-M7 header hilang:${k7_bad}"
fi

# K-M8: repo bersih dan guard Nginx (atau catatan L4-only)
tracked="$(git ls-files | grep -E '\.(sqlite3|key|pem)$' || true)"
nginx_conf=""
for f in /etc/nginx/sites-enabled/loglab-monitor-https /etc/nginx/conf.d/loglab-monitor-https.conf; do
    if [ -e "$f" ]; then nginx_conf="$f"; break; fi
done
k8_bad=""
[ -z "$tracked" ] || k8_bad=" berkas terlarang di Git: ${tracked}"
if [ -n "$nginx_conf" ]; then
    for want in "server_tokens off" "client_max_body_size 16k" "proxy_ssl_verify on"; do
        grep -q "$want" "$nginx_conf" || k8_bad="${k8_bad} nginx tanpa '${want}'"
    done
    k8_mode="Nginx aktif"
else
    k8_mode="L4-only (netsh portproxy), perlindungan header dan ukuran di Uvicorn"
fi
if [ -z "$k8_bad" ]; then
    ok "K-M8 repo bersih; ${k8_mode}"
else
    bad "K-M8${k8_bad}"
fi

echo "Hasil: ${PASS}/8 PASS, ${FAIL} FAIL"
[ "$FAIL" -eq 0 ] && [ "$PASS" -eq 8 ]
