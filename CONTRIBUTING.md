# Contributing to TinySysPanel

Thanks for your interest in improving TinySysPanel. This project is intentionally small and local-network focused, so contributions should keep the setup easy to understand and easy to run.

## Reporting Issues

When opening an issue, include:

- Your Windows version and Python version.
- Your Raspberry Pi model, OS version, and display model.
- Whether `/health` and `/stats` work from the PC.
- The value of `pc_api_url` with private details removed if needed.
- Logs, screenshots, or photos when they help explain the problem.

Do not post passwords, tokens, public IP addresses, or sensitive LAN details.

## Pull Requests

Before opening a pull request:

- Keep the change focused on one problem or feature.
- Explain why the change is needed.
- Update README or docs when commands, config keys, or behavior changes.
- Add screenshots or photos for display UI changes when possible.
- Confirm the existing startup commands still work.

## Code Style

- Prefer small functions with clear names.
- Catch hardware, file, and network errors at the boundary.
- Keep missing sensor data as `null` in the API and `N/A` in the display UI.
- Do not add heavy dependencies for V0.1.x features.
- Do not commit local secrets, real passwords, or personal network credentials.

## Testing Suggestions

Run syntax checks before submitting:

```bash
python -m py_compile pc-agent/main.py pc-agent/hardware_reader.py
python -m py_compile raspberry-pi-client/dashboard.py raspberry-pi-client/display.py
```

Smoke-test the Windows API:

```bash
curl http://127.0.0.1:5000/health
curl http://127.0.0.1:5000/stats
```

On Raspberry Pi, test the display client:

```bash
cd raspberry-pi-client
sudo python3 dashboard.py
```
