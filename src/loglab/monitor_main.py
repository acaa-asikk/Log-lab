"""Titik masuk Monitor untuk systemd/uvicorn: `loglab.monitor_main:app`.

Aplikasi dibuat saat pertama kali dipanggil (bukan saat import), dari variabel LOGLAB_* yang
sudah divalidasi kontrak. Paket model dimuat sekali; bila gagal, alasannya terlihat di dashboard
dan hasil ML ditandai failed, tanpa mematikan penerimaan event.
"""
from __future__ import annotations

import logging
import sys

from .config import Settings
from .model import ModelError, load_model
from .monitor_app import create_app


def configure_logging() -> None:
    """Teruskan log INFO milik loglab (mis. analysis_cycle) ke stderr agar tertangkap journald.

    Unit systemd menjalankan uvicorn dengan --log-level warning, yang hanya mengatur logger
    uvicorn; tanpa handler ini log INFO dari loglab.monitor dibuang. Aman dipanggil berulang.
    """
    logger = logging.getLogger("loglab")
    logger.setLevel(logging.INFO)
    if not any(getattr(h, "_loglab_monitor", False) for h in logger.handlers):
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
        handler._loglab_monitor = True
        logger.addHandler(handler)


def build_app():
    configure_logging()
    settings = Settings.from_env("monitor")
    package, error = None, None
    try:
        package = load_model(settings.model_path)
    except ModelError as exc:
        error = exc.code
    return create_app(settings, model=package, model_error=error, start_analysis=True)


class _LazyApp:
    """ASGI app yang membangun aplikasi sebenarnya pada panggilan pertama (startup uvicorn)."""

    def __init__(self) -> None:
        self._app = None

    async def __call__(self, scope, receive, send) -> None:
        if self._app is None:
            self._app = build_app()
        await self._app(scope, receive, send)


app = _LazyApp()
