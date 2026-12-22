#!/usr/bin/env bash
set -uo pipefail

PASS=0
FAIL=0

pass() {
  echo "[PASS] $1"
  PASS=$((PASS + 1))
}

fail() {
  echo "[FAIL] $1"
  FAIL=$((FAIL + 1))
}

check_perm() {
  local path="$1"
  local expected="$2"
  if [ ! -e "$path" ]; then
    echo "  - $path tidak ditemukan"
    return 1
  fi
  local actual
  actual="$(stat -c '%a %U:%G' "$path")"
  if [ "$actual" = "$expected" ]; then
    return 0
  else
    echo "  - $path: aktual='$actual' (harus='$expected')"
    return 1
  fi
}

echo "=== Audit Keamanan Source (VM A) — Modul 12 ==="

# K-S1: Listening Ports (hanya TCP 22 dan 8443 pada non-loopback IPv4)
BAD_PORTS="$(ss -lntupH 2>/dev/null | awk '{print $1, $5}' | grep '^tcp' | grep -vE '127\.0\.0\.1:|\[::1\]:|::1:' | grep -vE ':(22|8443)$' || true)"
if [ -z "$BAD_PORTS" ]; then
  pass "K-S1 Listening Ports hanya TCP 22 dan 8443 pada IPv4 non-loopback"
else
  fail "K-S1 Ditemukan port tak dikenal: $BAD_PORTS"
fi

# K-S2: Non-Root Process
PROC_USERS="$(ps -eo user:32=,args= | grep 'loglab\.source_main:app' | grep -v grep | awk '{print $1}' | sort -u || true)"
if [ "$PROC_USERS" = "loglab-svc" ]; then
  pass "K-S2 Proses loglab.source_main:app berjalan sebagai loglab-svc"
else
  fail "K-S2 User proses loglab.source_main:app tidak valid: '${PROC_USERS:-tidak ditemukan}'"
fi

# K-S3: Izin File Privat Persis
K3_OK=1
check_perm "/etc/loglab" "750 root:loglab-svc" || K3_OK=0
check_perm "/etc/loglab/source.env" "600 root:root" || K3_OK=0
check_perm "/etc/loglab/tls.key" "640 root:loglab-svc" || K3_OK=0
check_perm "/etc/loglab/test-accounts.json" "600 root:root" || K3_OK=0
check_perm "/var/lib/loglab" "700 loglab-svc:loglab-svc" || K3_OK=0
if [ "$K3_OK" -eq 1 ]; then
  pass "K-S3 Izin file dan direktori privat sesuai kontrak"
else
  fail "K-S3 Ada izin file/direktori yang tidak sesuai kontrak"
fi

# K-S4: CA Private Key Absen
if ! test -e /etc/loglab/ca.key; then
  pass "K-S4 /etc/loglab/ca.key tidak ada di VM A"
else
  fail "K-S4 /etc/loglab/ca.key ditemukan (seharusnya absen)"
fi

# K-S5: SSH Isolation
if ! runuser -u loglab-svc -- ls /home/loglab/.ssh >/dev/null 2>&1; then
  pass "K-S5 loglab-svc tidak dapat mengakses /home/loglab/.ssh"
else
  fail "K-S5 loglab-svc masih dapat mengakses /home/loglab/.ssh"
fi

# K-S6: Firewall Default-Deny
NFT_OUT="$(nft list ruleset 2>/dev/null || true)"
if echo "$NFT_OUT" | grep -q "table inet loglab_source" \
  && echo "$NFT_OUT" | awk '/chain input {/,/}/' | grep -q "policy drop;" \
  && echo "$NFT_OUT" | awk '/chain forward {/,/}/' | grep -q "policy drop;"; then
  pass "K-S6 Firewall nftables table inet loglab_source default-deny (policy drop)"
else
  fail "K-S6 Firewall nftables belum default-deny (table inet loglab_source / policy drop)"
fi

# K-S7: Repo Clean
BAD_FILES="$(git ls-files | grep -E '\.(sqlite3|key|pem)$' || true)"
if [ -z "$BAD_FILES" ]; then
  pass "K-S7 Repositori bersih dari file .sqlite3/.key/.pem"
else
  fail "K-S7 Ditemukan file terlarang di Git: $BAD_FILES"
fi

TOTAL=$((PASS + FAIL))
echo "=== Ringkasan: ${PASS}/${TOTAL} [PASS], ${FAIL} [FAIL] ==="
if [ "$FAIL" -eq 0 ]; then
  exit 0
else
  exit 1
fi
