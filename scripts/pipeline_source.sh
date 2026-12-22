#!/usr/bin/env bash
set -euo pipefail

echo "=== [Tahap 1] Quality Gate Lokal (Source) ==="
python3 scripts/check_contract.py
.venv/bin/python -m unittest discover -s tests -p "test_source.py" -v
.venv/bin/python -m unittest discover -s tests -p "test_sender.py" -v
.venv/bin/python -m unittest discover -s tests -p "test_health_source.py" -v
bash -n deployment/source/setup.sh

echo "=== [Tahap 2] Deploy ke VM A ==="
if [ -n "${VM_HOST:-}" ]; then
  rsync -az --delete src/ "${VM_HOST}:~/LogLab/src/"
  ssh "${VM_HOST}" "sudo systemctl restart loglab-source.service"
else
  echo "VM_HOST kosong -> lewati deploy rsync/restart."
fi

echo "=== [Tahap 3] Smoke Test (Source) ==="
if [ -n "${SOURCE_URL:-}" ] && [ -n "${CA_CERT:-}" ]; then
  .venv/bin/python scripts/check_source_health.py --url "${SOURCE_URL}" --ca "${CA_CERT}"
else
  .venv/bin/python scripts/first_check.py --role source
fi

echo "=== Pipeline Source Selesai (SUKSES) ==="
