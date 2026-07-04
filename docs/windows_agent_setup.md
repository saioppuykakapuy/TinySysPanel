# Windows Agent Setup

The Windows Agent exposes TinySysPanel's local HTTP API.

## Requirements

- Windows 10/11.
- Python 3.10 or newer.
- Optional NVIDIA GPU with `nvidia-smi` available in `PATH`.

## Install

```powershell
cd pc-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configure

For a fresh local config:

```powershell
copy config.example.json config.json
```

Edit `pc-agent/config.json`:

```json
{
  "host": "0.0.0.0",
  "port": 5000,
  "refresh_interval": 2,
  "enable_gpu": true,
  "enable_network": true
}
```

Use `0.0.0.0` when the Raspberry Pi should access the API from the LAN.

## Run

```powershell
python main.py
```

Or use the helper script:

```powershell
.\run_windows.bat
```

## Verify

```powershell
curl http://127.0.0.1:5000/health
curl http://127.0.0.1:5000/stats
```

Expected health response:

```json
{
  "ok": true,
  "service": "TinySysPanel PC Agent"
}
```

## Windows Firewall

If the Raspberry Pi cannot connect:

1. Open Windows Defender Firewall.
2. Allow Python through private networks, or add an inbound TCP rule for port `5000`.
3. Confirm the PC and Pi are on the same LAN.

## NVIDIA GPU Notes

The agent calls:

```powershell
nvidia-smi --query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total --format=csv,noheader,nounits
```

If this command fails, GPU fields are returned as `null`; the service still runs.
