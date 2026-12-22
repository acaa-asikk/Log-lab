#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "=== TAHAP 1: Quality dan Model Checksum Gate ==="
python3 scripts/check_contract.py
(cd models/baseline-v1 && sha256sum -c model.json.sha256)
.venv/bin/python -m unittest discover -s tests -p "test_monitor*.py" -v
.venv/bin/python -m unittest discover -s tests -p "test_ml_pipeline.py" -v
.venv/bin/python -m unittest discover -s tests -p "test_health_monitor.py" -v

echo "=== TAHAP 2: Deploy ke VM B ==="
if [ -n "${VM_HOST:-}" ]; then
  rsync -az --delete src/ "${VM_HOST}:~/LogLab/src/"
  ssh "${VM_HOST}" "sudo bash -c 'cd /var/lib/loglab && sha256sum -c model.json.sha256' && sudo systemctl restart loglab-monitor.service"
  sleep "${DEPLOY_WAIT:-10}"
else
  echo "Tahap 2 dilewati: VM_HOST kosong"
fi

echo "=== TAHAP 3: Smoke Test ==="
if [ -n "${MONITOR_URL:-}" ] && [ -n "${CA_CERT:-}" ]; then
  .venv/bin/python scripts/check_monitor_health.py --url "${MONITOR_URL}" --ca "${CA_CERT}"
  if [ -n "${SOURCE_ENV:-}" ] || [ -n "${TOKEN:-}" ]; then
    .venv/bin/python -m loglab.peer_sim source --monitor-url "${MONITOR_URL}" --ca "${CA_CERT}" ${SOURCE_ENV:+--env-file "${SOURCE_ENV}"} ${TOKEN:+--token "${TOKEN}"} ${STATE_FILE:+--state-file "${STATE_FILE}"} --scenario SC-01,SC-04
  fi
else
  .venv/bin/python scripts/first_check.py --role monitor
fi
echo "=== PIPELINE SELESAI ==="
