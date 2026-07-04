# TinySysPanel API

The Windows Agent serves a minimal JSON API for the Raspberry Pi client.

Default bind address:

```text
http://0.0.0.0:5000
```

## `GET /health`

Returns service health.

Example response:

```json
{
  "ok": true,
  "service": "TinySysPanel PC Agent"
}
```

## `GET /stats`

Returns PC hardware stats.

Example response:

```json
{
  "ok": true,
  "pc_name": "DESKTOP-XXXX",
  "timestamp": 1780000000,
  "cpu": {
    "usage": 35.2,
    "temp": null
  },
  "ram": {
    "used_gb": 8.6,
    "total_gb": 16.0,
    "percent": 53.7
  },
  "gpu": {
    "name": "NVIDIA GeForce RTX 4070",
    "usage": 42.0,
    "temp": 65.0,
    "vram_used_gb": 3.1,
    "vram_total_gb": 12.0
  },
  "network": {
    "upload_kbps": 120.5,
    "download_kbps": 1024.8
  },
  "disk": {
    "percent": 68.4
  }
}
```

## Null Values

`null` means the current platform or hardware source did not provide that value. The Raspberry Pi client displays these values as `N/A`.

Common null values:

- `cpu.temp` on Windows.
- all `gpu` fields when `nvidia-smi` is unavailable.
- `network.upload_kbps` / `network.download_kbps` when network collection is disabled.

## Error Shape

Unexpected API failures are caught and returned as JSON:

```json
{
  "ok": false,
  "error": "error message"
}
```
