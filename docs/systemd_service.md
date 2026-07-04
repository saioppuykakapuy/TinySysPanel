# Raspberry Pi systemd Service

This guide shows how to run TinySysPanel automatically when the Raspberry Pi boots.

The example assumes the project is installed at:

```text
/home/cjf/tinysyspanel
```

Replace `/home/cjf/tinysyspanel` with your own project path if you installed TinySysPanel somewhere else.

## Service File

Create the service:

```bash
sudo nano /etc/systemd/system/tinysyspanel.service
```

Paste:

```ini
[Unit]
Description=TinySysPanel Raspberry Pi Display Client
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=root
WorkingDirectory=/home/cjf/tinysyspanel/raspberry-pi-client
ExecStartPre=/bin/sleep 10
ExecStart=/usr/bin/python3 /home/cjf/tinysyspanel/raspberry-pi-client/dashboard.py
Restart=always
RestartSec=5
Environment=SDL_FBDEV=/dev/fb1
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

`User=root` is used because writing to `/dev/fb1` often requires framebuffer permission. If you configure framebuffer permissions differently, you can run the service as another user.

## Enable and Start

```bash
sudo systemctl daemon-reload
sudo systemctl enable tinysyspanel
sudo systemctl start tinysyspanel
```

## Check Status

```bash
sudo systemctl status tinysyspanel
```

## View Logs

```bash
journalctl -u tinysyspanel -f
```

## Stop and Disable

```bash
sudo systemctl stop tinysyspanel
sudo systemctl disable tinysyspanel
```

## Notes

- If the screen briefly shows `PC OFFLINE` after boot, keep or increase `ExecStartPre=/bin/sleep 10`.
- If the PC IP address is wrong, edit `raspberry-pi-client/config.json` and update `pc_api_url`.
- If your display is not `/dev/fb1`, update both `config.json` and the `Environment=SDL_FBDEV=/dev/fb1` line.
- If your project path is different, update `WorkingDirectory` and `ExecStart`.
- After editing the service file, run `sudo systemctl daemon-reload` again.
