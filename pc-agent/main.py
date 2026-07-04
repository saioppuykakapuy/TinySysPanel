"""TinySysPanel Windows PC Agent HTTP API."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict

from flask import Flask, jsonify

from hardware_reader import HardwareReader


DEFAULT_CONFIG: Dict[str, Any] = {
    "host": "0.0.0.0",
    "port": 5000,
    "refresh_interval": 2,
    "enable_gpu": True,
    "enable_network": True,
}


def load_config(path: str = "config.json") -> Dict[str, Any]:
    """Load config.json and merge it with safe defaults."""
    config = DEFAULT_CONFIG.copy()
    config_path = Path(path)
    if not config_path.exists():
        return config

    try:
        loaded = json.loads(config_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            config.update({key: loaded[key] for key in config if key in loaded})
    except Exception as exc:
        logging.warning("Failed to load %s: %s. Using defaults.", config_path, exc)

    config["port"] = _coerce_int(config.get("port"), DEFAULT_CONFIG["port"])
    config["refresh_interval"] = _coerce_float(
        config.get("refresh_interval"),
        DEFAULT_CONFIG["refresh_interval"],
    )
    config["enable_gpu"] = bool(config.get("enable_gpu", True))
    config["enable_network"] = bool(config.get("enable_network", True))
    config["host"] = str(config.get("host") or DEFAULT_CONFIG["host"])
    return config


def create_app(config: Dict[str, Any] | None = None) -> Flask:
    """Create a Flask app. Useful for tests and direct execution."""
    active_config = config or load_config()
    reader = HardwareReader(
        refresh_interval=active_config["refresh_interval"],
        enable_gpu=active_config["enable_gpu"],
        enable_network=active_config["enable_network"],
    )

    app = Flask(__name__)

    @app.get("/health")
    def health():
        return jsonify({"ok": True, "service": "TinySysPanel PC Agent"})

    @app.get("/stats")
    def stats():
        try:
            return jsonify(reader.get_stats())
        except Exception as exc:
            logging.exception("Unexpected /stats failure")
            return jsonify({"ok": False, "error": str(exc)}), 500

    return app


def _coerce_int(value: Any, fallback: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def _coerce_float(value: Any, fallback: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    runtime_config = load_config()
    flask_app = create_app(runtime_config)
    logging.info(
        "Starting TinySysPanel PC Agent on http://%s:%s",
        runtime_config["host"],
        runtime_config["port"],
    )
    flask_app.run(
        host=runtime_config["host"],
        port=runtime_config["port"],
        threaded=True,
    )
