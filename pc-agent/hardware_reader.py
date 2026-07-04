"""Hardware data collection for TinySysPanel PC Agent.

The reader keeps each hardware area isolated so a failed GPU, disk, or
temperature probe does not break the whole /stats response.
"""

from __future__ import annotations

import csv
import os
import platform
import socket
import subprocess
import time
from io import StringIO
from typing import Any, Callable, Dict, Optional, Tuple

try:
    import psutil
except Exception:  # pragma: no cover - psutil is expected in requirements.
    psutil = None  # type: ignore[assignment]


JsonDict = Dict[str, Any]


def _round_or_none(value: Optional[float], digits: int = 1) -> Optional[float]:
    if value is None:
        return None
    return round(float(value), digits)


def _bytes_to_gb(value: float) -> float:
    return value / (1024 ** 3)


class HardwareReader:
    """Collects PC stats with short-lived caching.

    refresh_interval is used as a cache window. This prevents slow probes such
    as nvidia-smi from running more often than the display refresh cadence.
    """

    def __init__(
        self,
        refresh_interval: float = 2.0,
        enable_gpu: bool = True,
        enable_network: bool = True,
    ) -> None:
        self.refresh_interval = max(float(refresh_interval), 0.1)
        self.enable_gpu = bool(enable_gpu)
        self.enable_network = bool(enable_network)
        self._cached_stats: Optional[JsonDict] = None
        self._cached_at = 0.0
        self._last_net_sample: Optional[Tuple[float, int, int]] = None

    def get_stats(self) -> JsonDict:
        """Return a complete stats payload.

        This method catches errors per section, so the API can still return a
        useful JSON document when a specific hardware source is unavailable.
        """
        now = time.time()
        if self._cached_stats and now - self._cached_at < self.refresh_interval:
            return self._cached_stats

        stats: JsonDict = {
            "ok": True,
            "pc_name": socket.gethostname(),
            "timestamp": int(now),
            "cpu": self._safe_call(
                self._read_cpu,
                {"usage": None, "temp": None},
            ),
            "ram": self._safe_call(
                self._read_ram,
                {"used_gb": None, "total_gb": None, "percent": None},
            ),
            "gpu": self._safe_call(
                self._read_gpu if self.enable_gpu else self._empty_gpu,
                self._empty_gpu(),
            ),
            "network": self._safe_call(
                self._read_network if self.enable_network else self._empty_network,
                self._empty_network(),
            ),
            "disk": self._safe_call(
                self._read_disk,
                {"percent": None},
            ),
        }

        self._cached_stats = stats
        self._cached_at = now
        return stats

    def _safe_call(self, func: Callable[[], JsonDict], fallback: JsonDict) -> JsonDict:
        try:
            return func()
        except Exception:
            return fallback

    def _read_cpu(self) -> JsonDict:
        if psutil is None:
            return {"usage": None, "temp": None}

        return {
            "usage": _round_or_none(psutil.cpu_percent(interval=0.1)),
            "temp": self._read_cpu_temperature(),
        }

    def _read_cpu_temperature(self) -> Optional[float]:
        if psutil is None or not hasattr(psutil, "sensors_temperatures"):
            return None

        try:
            temperatures = psutil.sensors_temperatures(fahrenheit=False)
        except Exception:
            return None

        preferred_keys = ("coretemp", "k10temp", "cpu_thermal", "acpitz")
        for key in preferred_keys:
            for entry in temperatures.get(key, []):
                current = getattr(entry, "current", None)
                if current is not None:
                    return _round_or_none(float(current))

        for entries in temperatures.values():
            for entry in entries:
                current = getattr(entry, "current", None)
                if current is not None:
                    return _round_or_none(float(current))
        return None

    def _read_ram(self) -> JsonDict:
        if psutil is None:
            return {"used_gb": None, "total_gb": None, "percent": None}

        memory = psutil.virtual_memory()
        return {
            "used_gb": _round_or_none(_bytes_to_gb(memory.used)),
            "total_gb": _round_or_none(_bytes_to_gb(memory.total)),
            "percent": _round_or_none(memory.percent),
        }

    def _read_disk(self) -> JsonDict:
        if psutil is None:
            return {"percent": None}

        if platform.system().lower() == "windows":
            root_path = os.environ.get("SystemDrive", "C:") + "\\"
        else:
            root_path = "/"

        usage = psutil.disk_usage(root_path)
        return {"percent": _round_or_none(usage.percent)}

    def _read_network(self) -> JsonDict:
        if psutil is None:
            return self._empty_network()

        counters = psutil.net_io_counters()
        current = (time.time(), int(counters.bytes_sent), int(counters.bytes_recv))

        if self._last_net_sample is None:
            self._last_net_sample = current
            return {"upload_kbps": 0.0, "download_kbps": 0.0}

        last_time, last_sent, last_recv = self._last_net_sample
        elapsed = max(current[0] - last_time, 0.001)
        sent_delta = max(current[1] - last_sent, 0)
        recv_delta = max(current[2] - last_recv, 0)
        self._last_net_sample = current

        return {
            "upload_kbps": _round_or_none((sent_delta * 8) / elapsed / 1000),
            "download_kbps": _round_or_none((recv_delta * 8) / elapsed / 1000),
        }

    def _read_gpu(self) -> JsonDict:
        """Read the first NVIDIA GPU using nvidia-smi.

        If nvidia-smi is not installed or no NVIDIA card is present, return a
        schema-compatible object with null values.
        """
        command = [
            "nvidia-smi",
            "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
            "--format=csv,noheader,nounits",
        ]
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=3,
                check=False,
                creationflags=creationflags,
            )
        except Exception:
            return self._empty_gpu()

        if result.returncode != 0 or not result.stdout.strip():
            return self._empty_gpu()

        reader = csv.reader(StringIO(result.stdout.strip()))
        try:
            row = next(reader)
        except Exception:
            return self._empty_gpu()

        if len(row) < 5:
            return self._empty_gpu()

        name, usage, temp, memory_used, memory_total = [item.strip() for item in row[:5]]
        return {
            "name": name or None,
            "usage": _round_or_none(self._to_float_or_none(usage)),
            "temp": _round_or_none(self._to_float_or_none(temp)),
            "vram_used_gb": _round_or_none(
                self._mib_to_gb_or_none(self._to_float_or_none(memory_used))
            ),
            "vram_total_gb": _round_or_none(
                self._mib_to_gb_or_none(self._to_float_or_none(memory_total))
            ),
        }

    def _empty_gpu(self) -> JsonDict:
        return {
            "name": None,
            "usage": None,
            "temp": None,
            "vram_used_gb": None,
            "vram_total_gb": None,
        }

    def _empty_network(self) -> JsonDict:
        return {"upload_kbps": None, "download_kbps": None}

    def _to_float_or_none(self, value: str) -> Optional[float]:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _mib_to_gb_or_none(self, value: Optional[float]) -> Optional[float]:
        if value is None:
            return None
        return value / 1024
