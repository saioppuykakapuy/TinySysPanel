# TinySysPanel 中文说明

## 项目简介

TinySysPanel 是一个迷你电脑硬件监控副屏项目。它可以让 Windows 电脑运行一个轻量级 Python 采集程序，然后由树莓派通过局域网读取电脑状态数据，并显示到 3.5 寸 SPI 小屏上。

一句话介绍：把树莓派 3.5 寸小屏变成电脑硬件监控副屏。

## 项目效果

TinySysPanel 在小屏上显示的内容包括：

- CPU 使用率
- CPU 温度，Windows 获取不到时显示 `N/A`
- 内存使用情况
- GPU 使用率
- GPU 温度
- GPU 显存
- 网络上传 / 下载速度
- 磁盘使用率
- `PC ONLINE` / `PC OFFLINE` 状态
- CPU / GPU 趋势图

## 工作原理

```text
Windows PC Agent
↓
提供 HTTP API，例如 /stats
↓
树莓派通过局域网请求 API
↓
pygame 将数据绘制成界面
↓
写入 /dev/fb1 显示到 3.5 寸 SPI 小屏
```

Windows 端负责采集电脑状态，树莓派端只负责请求数据和绘制界面。这样做的好处是结构简单，便于调试，也方便后续扩展其他显示客户端。

## 项目结构

- `pc-agent/`：Windows 电脑端数据采集服务，提供 `/health` 和 `/stats` API。
- `raspberry-pi-client/`：树莓派小屏显示客户端，通过 pygame 写入 framebuffer。
- `docs/`：安装、自启和排障文档。
- `assets/`：项目截图和演示 GIF。
- `.github/`：GitHub Issue 和 Pull Request 模板。

## 已测试硬件环境

当前项目已在以下环境测试：

- Raspberry Pi 4B
- Raspberry Pi OS / Debian
- LCDWiki / GoodTFT 3.5 寸 SPI 屏
- ILI9486 显示芯片
- framebuffer：`/dev/fb1`
- Windows 电脑
- NVIDIA GPU，GPU 数据通过 `nvidia-smi` 获取，获取不到时显示 `N/A`

注意：这里描述的是已测试环境，不代表支持所有 SPI 屏幕。不同屏幕可能需要不同的驱动、overlay、旋转方向或 framebuffer 设备。

## Windows 端运行步骤

进入 Windows 采集端目录：

```powershell
cd pc-agent
copy config.example.json config.json
pip install -r requirements.txt
python main.py
```

启动后在 Windows 浏览器或 PowerShell 中访问：

```text
http://127.0.0.1:5000/health
http://127.0.0.1:5000/stats
```

如果树莓派访问不到 Windows 端 API，需要放行 Windows 防火墙的 TCP `5000` 端口。

## 树莓派端运行步骤

进入树莓派显示端目录：

```bash
cd raspberry-pi-client
cp config.example.json config.json
nano config.json
```

把配置中的：

```text
http://YOUR_PC_IP:5000/stats
```

改成 Windows 电脑的局域网 IP，例如：

```text
http://192.168.x.x:5000/stats
```

然后运行：

```bash
pip install -r requirements.txt
sudo python3 dashboard.py
```

也可以使用脚本运行：

```bash
chmod +x run_pi.sh
./run_pi.sh
```

`sudo` 通常是必须的，因为写入 `/dev/fb1` 需要 framebuffer 权限。

## systemd 开机自启

树莓派开机自启可以参考：

[docs/systemd_service.md](docs/systemd_service.md)

常用命令：

```bash
sudo systemctl start tinysyspanel
sudo systemctl stop tinysyspanel
sudo systemctl restart tinysyspanel
sudo systemctl status tinysyspanel
journalctl -u tinysyspanel -f
```

如果开机后短时间显示 `PC OFFLINE`，通常是网络或 Windows Agent 还没准备好，可以在 systemd 服务中加入或增加：

```ini
ExecStartPre=/bin/sleep 10
```

## 常见问题

### 问题一：一直显示 `PC OFFLINE`

可能原因：

- Windows PC Agent 没有运行。
- `config.json` 里的 IP 写错。
- Windows 防火墙拦截 `5000` 端口。
- 树莓派和 Windows 不在同一局域网。

解决方法：

- 在树莓派执行 `curl http://YOUR_PC_IP:5000/health` 测试。
- 确认 Windows 上 `python main.py` 正在运行。
- 放行 Windows 防火墙 `5000` 端口。

### 问题二：`/dev/fb1 not found`

可能原因：

- 3.5 寸 SPI 屏幕驱动没有安装。
- framebuffer 设备不是 `/dev/fb1`。

解决方法：

```bash
ls /dev/fb*
cat /proc/fb
```

如果只有 `/dev/fb0`，需要重新检查屏幕驱动、SPI overlay 和启动配置。

### 问题三：GPU 显示 `N/A`

常见原因：

- `nvidia-smi` 不可用。
- 电脑不是 NVIDIA 显卡。
- NVIDIA 驱动没有正确安装。

这不会影响 CPU、内存、网络和磁盘数据显示。

### 问题四：CPU 温度显示 `N/A`

Windows 上 `psutil` 通常无法直接读取 CPU 温度。这是正常情况，不影响其他数据显示。

### 问题五：树莓派开机后短时间显示 `OFFLINE`

服务可能启动太早，网络或 Windows PC Agent 还没准备好。可以在 systemd 服务中加入：

```ini
ExecStartPre=/bin/sleep 10
```

## 安全说明

TinySysPanel 默认用于局域网环境，不建议将 `5000` 端口暴露到公网。项目没有默认认证机制，请只在可信网络中使用。

## 适合人群

- 树莓派玩家
- 嵌入式初学者
- 桌搭爱好者
- 想做硬件监控副屏的用户
- Python / Linux / IoT 学习者

## 后续计划

以下内容为计划中，不代表当前版本已经实现：

- Web 预览页面
- 更多主题样式
- ESP32 TFT 客户端
- Windows 托盘模式
- 自动发现 PC Agent
- 更多屏幕布局

## License

本项目使用 MIT License。详见 [LICENSE](LICENSE)。
