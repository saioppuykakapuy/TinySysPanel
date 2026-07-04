"""TinySysPanel Raspberry Pi dashboard client."""

from __future__ import annotations

import json
import logging
import signal
import time
from collections import deque
from pathlib import Path
from typing import Any, Deque, Dict, Optional, Tuple

import requests

from display import TinySysPanelDisplay


DEFAULT_CONFIG: Dict[str, Any] = {
    "pc_api_url": "http://YOUR_PC_IP:5000/stats",
    "screen_width": 480,
    "screen_height": 320,
    "framebuffer": "/dev/fb1",
    "refresh_interval": 2,
    "theme": "dark",
    "show_local_pi_stats": False,
}


def load_config(path: str = "config.json") -> Dict[str, Any]:
    """Load dashboard config. Missing or invalid files fall back to defaults."""
    config = DEFAULT_CONFIG.copy()
    config_path = Path(path)
    if not config_path.exists():
        config_path = Path(__file__).with_name(path)

    if not config_path.exists():
        return config

    try:
        loaded = json.loads(config_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            config.update({key: loaded[key] for key in config if key in loaded})
    except Exception as exc:
        logging.warning("Failed to load %s: %s. Using defaults.", config_path, exc)

    config["screen_width"] = _coerce_int(config.get("screen_width"), 480)
    config["screen_height"] = _coerce_int(config.get("screen_height"), 320)
    config["refresh_interval"] = max(_coerce_float(config.get("refresh_interval"), 2.0), 1.0)
    config["pc_api_url"] = str(config.get("pc_api_url") or DEFAULT_CONFIG["pc_api_url"])
    config["framebuffer"] = str(config.get("framebuffer") or DEFAULT_CONFIG["framebuffer"])
    config["theme"] = str(config.get("theme") or DEFAULT_CONFIG["theme"])
    config["show_local_pi_stats"] = bool(config.get("show_local_pi_stats", False))
    return config


def fetch_pc_stats(url: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Fetch /stats from the Windows PC Agent."""
    try:
        response = requests.get(url, timeout=3)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        return None, str(exc)

    if not isinstance(payload, dict):
        return None, "Invalid JSON payload"
    if payload.get("ok") is not True:
        return None, str(payload.get("error") or "Agent returned ok=false")
    return payload, None


def append_history(history: Deque[Optional[float]], value: Any) -> None:
    try:
        if value is None:
            history.append(None)
        else:
            history.append(float(value))
    except (TypeError, ValueError):
        history.append(None)


def run_dashboard(config: Dict[str, Any]) -> None:
    display = TinySysPanelDisplay(
        width=config["screen_width"],
        height=config["screen_height"],
        framebuffer=config["framebuffer"],
        theme=config["theme"],
    )
    cpu_history: Deque[Optional[float]] = deque(maxlen=60)
    gpu_history: Deque[Optional[float]] = deque(maxlen=60)
    running = True

    def stop(_signum: int, _frame: Any) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    try:
        while running:
            stats, error = fetch_pc_stats(config["pc_api_url"])
            if stats:
                cpu = stats.get("cpu") or {}
                gpu = stats.get("gpu") or {}
                append_history(cpu_history, cpu.get("usage"))
                append_history(gpu_history, gpu.get("usage"))
                display.render_online(stats, cpu_history, gpu_history)
            else:
                display.render_offline(error or "Unknown connection error")

            sleep_until_next_tick(config["refresh_interval"], lambda: running)
    finally:
        display.close()


def sleep_until_next_tick(seconds: float, should_continue) -> None:
    """Sleep in small chunks so Ctrl+C exits promptly."""
    deadline = time.time() + seconds
    while should_continue() and time.time() < deadline:
        time.sleep(min(0.2, max(deadline - time.time(), 0)))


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
    run_dashboard(load_config())
