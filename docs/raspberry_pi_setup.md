# Raspberry Pi Setup

The Raspberry Pi client renders the Windows Agent data to a 480 x 320 framebuffer display.

## Target Hardware

- Raspberry Pi 4B.
- Raspberry Pi OS / Debian trixie, aarch64.
- LCDWiki 3.5 inch RPi Display.
- ILI9486 display controller.
- ADS7846 / XPT2046 touch controller.
- GPIO / SPI interface.
- Landscape orientation with `rotate=90`.
- Preferred framebuffer: `/dev/fb1`.

## Display Configuration

Edit `/boot/firmware/config.txt` on current Raspberry Pi OS releases. On older images the file may be `/boot/config.txt`.

Example:

```ini
dtparam=spi=on
dtoverlay=tft35a:rotate=90
hdmi_cvt 480 320 60 6 0 0 0
```

Reboot after changing the display config:

```bash
sudo reboot
```

Check for the framebuffer:

```bash
ls -l /dev/fb*
```

V0.1.2 defaults to `/dev/fb1`.

The client first tries pygame's display backend. If SDL cannot open the framebuffer directly, it renders to a pygame surface and writes RGB565 pixels to the framebuffer device.

## Install

```bash
cd raspberry-pi-client
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Depending on your image, pygame may need system libraries:

```bash
sudo apt update
sudo apt install -y python3-pygame libsdl2-dev
```

## Configure

Edit `raspberry-pi-client/config.json`:

```json
{
  "pc_api_url": "http://YOUR_PC_IP:5000/stats",
  "screen_width": 480,
  "screen_height": 320,
  "framebuffer": "/dev/fb1",
  "refresh_interval": 2,
  "theme": "dark",
  "show_local_pi_stats": false
}
```

Replace `YOUR_PC_IP` with your Windows PC LAN IP.

For a fresh local config, copy the example first:

```bash
cp config.example.json config.json
```

## Run

```bash
sudo python3 dashboard.py
```

`sudo` is usually required because writing to `/dev/fb1` needs permission.

Or use the helper script:

```bash
chmod +x run_pi.sh
./run_pi.sh
```

## Refresh Rate

The SPI LCD is much slower than an HDMI display. Keep `refresh_interval` at `2` seconds or higher unless you have tested your specific panel.
