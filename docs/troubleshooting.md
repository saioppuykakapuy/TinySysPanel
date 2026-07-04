# Troubleshooting

## `PC OFFLINE` on the Raspberry Pi

- Confirm the Windows Agent is running.
- Open `http://127.0.0.1:5000/health` on the Windows PC.
- Replace `YOUR_PC_IP` in `raspberry-pi-client/config.json` with the real PC LAN IP.
- Allow TCP port `5000` through Windows Firewall.
- Confirm both devices are on the same subnet.

## Wrong PC IP Address

Run `ipconfig` on Windows and copy the active LAN IPv4 address into `raspberry-pi-client/config.json`:

```json
{
  "pc_api_url": "http://YOUR_PC_IP:5000/stats"
}
```

## `/stats` Works but GPU Is `null`

V0.1 only supports NVIDIA GPUs through `nvidia-smi`.

Run this on Windows:

```powershell
nvidia-smi
```

If the command is missing or fails, TinySysPanel keeps GPU fields as `null`, and the Pi displays `N/A`.

## CPU Temperature Is `N/A`

This is expected on many Windows systems. `psutil` often cannot access CPU temperature sensors on Windows.

## No Output on `/dev/fb1`

Check that SPI and the TFT overlay are enabled:

```bash
grep -E "dtparam=spi|dtoverlay=tft35a" /boot/firmware/config.txt
ls -l /dev/fb*
```

If the display appears as `/dev/fb0`, update `raspberry-pi-client/config.json`:

```json
{
  "framebuffer": "/dev/fb0"
}
```

Keep the other config keys in the same file.

## Pygame Cannot Open the Display

Try running from a local terminal session instead of SSH first. Then try:

```bash
sudo SDL_FBDEV=/dev/fb1 SDL_VIDEODRIVER=fbcon python3 dashboard.py
```

On some Raspberry Pi OS images, installing the packaged pygame build helps:

```bash
sudo apt install -y python3-pygame
```

## Screen Flickers or Feels Slow

Increase the refresh interval:

```json
{
  "refresh_interval": 3
}
```

The SPI panel is bandwidth-limited; avoid high-frequency animation.

## Raspberry Pi Service Starts Too Early

If TinySysPanel starts before networking is ready, the display may briefly show `PC OFFLINE`. Keep or increase this line in the systemd service:

```ini
ExecStartPre=/bin/sleep 10
```
