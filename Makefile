PYTHON ?= python3
VENV_PYTHON := .venv/bin/python
ROLE ?= source

LOGLAB_BUNDLE_OUT ?= $(HOME)/loglab-bundle

.PHONY: help check-contract test-contract dev-setup test first-check lab-bundle setup-source setup-monitor container-private container-build container-up container-check container-e2e container-down peer-monitor peer-source generate-dataset train-model dev-sync pipeline-source pipeline-monitor
help:
	@echo "dev-setup     : siapkan .venv Python 3.13, install lock, jalankan tes fondasi"
	@echo "first-check ROLE=source|monitor : contoh fondasi, bukan aplikasi asli"
	@echo "test          : semua tes yang sudah tersedia"
	@echo "check-contract / test-contract : pemeriksaan aturan konfigurasi"
	@echo "lab-bundle    : (host) buat bundle env/TLS/akun di LOGLAB_BUNDLE_OUT (default ~/loglab-bundle), di luar Git"
	@echo "setup-source  : (VM A) sudo make setup-source LOGLAB_BUNDLE=/folder/bundle [LOGLAB_SKIP_FIREWALL=1]"
	@echo "setup-monitor : (VM B) sudo make setup-monitor LOGLAB_BUNDLE=/folder/bundle [LOGLAB_SKIP_FIREWALL=1]"
	@echo "container-private : (lab) buat folder privat uji di LOGLAB_PRIVATE_DIR (default ~/loglab-private, di luar Git)"
	@echo "container-build / container-up / container-check / container-down : Modul 7, dua service container"
	@echo "container-e2e : build, start, health, login, dan cek event di Monitor"
	@echo "peer-monitor  : (Erna) jalankan HTTPS Monitor simulator mandiri (lihat docs/PENGEMBANGAN-TERDISTRIBUSI.md)"
	@echo "peer-source   : (Arhasya) kirim skenario SC-01..SC-08 via HTTPS ke Monitor (butuh MONITOR_URL, CA, ENV_FILE)"
	@echo "generate-dataset / train-model : latih dan verifikasi paket model baseline F-05 (models/baseline-v1)"
	@echo "dev-sync      : sinkronkan src/ dan restart service di VM dev (butuh VM_HOST=user@ip ROLE=source|monitor)"

check-contract:
	$(PYTHON) scripts/check_contract.py

test-contract:
	$(PYTHON) -m unittest discover -s tests -p test_contract.py -v

dev-setup:
	$(PYTHON) scripts/dev_setup.py --python "$(PYTHON)"

test:
	$(VENV_PYTHON) -m unittest discover -s tests -v

first-check:
	$(VENV_PYTHON) scripts/first_check.py --role "$(ROLE)"

lab-bundle:
	$(PYTHON) scripts/make_lab_bundle.py --out "$(LOGLAB_BUNDLE_OUT)"

setup-source:
	bash deployment/source/setup.sh

setup-monitor:
	bash deployment/monitor/setup.sh

LOGLAB_PRIVATE_DIR ?= $(HOME)/loglab-private
COMPOSE := docker compose -f deployment/container/compose.yaml

container-private:
	bash deployment/container/make-private.sh "$(LOGLAB_PRIVATE_DIR)"

container-build:
	LOGLAB_PRIVATE_DIR="$(LOGLAB_PRIVATE_DIR)" $(COMPOSE) build

container-up:
	LOGLAB_PRIVATE_DIR="$(LOGLAB_PRIVATE_DIR)" $(COMPOSE) up -d

container-check:
	LOGLAB_PRIVATE_DIR="$(LOGLAB_PRIVATE_DIR)" $(COMPOSE) ps

container-e2e:
	LOGLAB_PRIVATE_DIR="$(LOGLAB_PRIVATE_DIR)" bash deployment/container/smoke-e2e.sh

container-down:
	LOGLAB_PRIVATE_DIR="$(LOGLAB_PRIVATE_DIR)" $(COMPOSE) down

PEER_HOST ?= 0.0.0.0
PEER_PORT ?= 9443
MONITOR_URL ?= https://127.0.0.1:8443
SCENARIO ?= all
LOAD_COUNT ?= 0
RPS ?= 5
MODEL_OUT ?= models/baseline-v1
DATASET_OUT ?= $(MODEL_OUT)

peer-monitor:
	$(VENV_PYTHON) -m loglab.peer_sim monitor --host "$(PEER_HOST)" --port "$(PEER_PORT)" $(if $(ENV_FILE),--env-file "$(ENV_FILE)") $(if $(TOKEN),--token "$(TOKEN)") $(if $(AUTO_TLS_DIR),--auto-tls-dir "$(AUTO_TLS_DIR)") $(if $(SAN),--san "$(SAN)") $(if $(CERT),--cert "$(CERT)" --key "$(KEY)")

peer-source:
	$(VENV_PYTHON) -m loglab.peer_sim source --monitor-url "$(MONITOR_URL)" --ca "$(CA)" --scenario "$(SCENARIO)" --load-count "$(LOAD_COUNT)" --rps "$(RPS)" $(if $(ENV_FILE),--env-file "$(ENV_FILE)") $(if $(TOKEN),--token "$(TOKEN)") $(if $(STATE_FILE),--state-file "$(STATE_FILE)")

generate-dataset:
	$(PYTHON) scripts/generate_dataset.py --out "$(DATASET_OUT)"

train-model:
	$(PYTHON) scripts/train_model.py --out "$(MODEL_OUT)"

dev-sync:
	@test -n "$(VM_HOST)" || { echo "Set VM_HOST=loglab@<ip-vm>"; exit 2; }
	rsync -az --delete src/ "$(VM_HOST):~/LogLab/src/"
	ssh "$(VM_HOST)" "sudo systemctl restart loglab-$(ROLE)"

pipeline-monitor:
	bash scripts/pipeline_monitor.sh

pipeline-source:
	bash scripts/pipeline_source.sh
