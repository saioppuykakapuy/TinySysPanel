"""Pygame framebuffer renderer for the 480x320 TinySysPanel dashboard."""

from __future__ import annotations

import os
from typing import Any, Dict, Iterable, List, Optional, Tuple

import pygame


Color = Tuple[int, int, int]
JsonDict = Dict[str, Any]


class TinySysPanelDisplay:
    """Render PC stats to a small Raspberry Pi SPI framebuffer display."""

    def __init__(
        self,
        width: int = 480,
        height: int = 320,
        framebuffer: str = "/dev/fb1",
        theme: str = "dark",
    ) -> None:
        self.width = int(width)
        self.height = int(height)
        self.framebuffer = framebuffer
        self.theme = theme
        self.colors = self._build_theme(theme)
        self.direct_framebuffer = False

        # These variables must be set before pygame.display.init().
        os.environ.setdefault("SDL_VIDEODRIVER", "fbcon")
        os.environ["SDL_FBDEV"] = framebuffer
        os.environ.setdefault("SDL_NOMOUSE", "1")

        pygame.init()
        pygame.font.init()
        try:
            pygame.mouse.set_visible(False)
            self.screen = pygame.display.set_mode((self.width, self.height))
            pygame.display.set_caption("TinySysPanel")
        except pygame.error:
            # SDL2 builds on newer Raspberry Pi OS images may not expose fbcon.
            # Keep pygame as the renderer and flush the RGB565 pixels manually.
            self.direct_framebuffer = True
            self.screen = pygame.Surface((self.width, self.height))

        self.font_title = self._font(30, bold=True)
        self.font_status = self._font(20, bold=True)
        self.font_body = self._font(17)
        self.font_small = self._font(15)
        self.font_tiny = self._font(12)

    def render_online(
        self,
        stats: JsonDict,
        cpu_history: Iterable[Optional[float]],
        gpu_history: Iterable[Optional[float]],
    ) -> None:
        """Render the normal online dashboard."""
        self.screen.fill(self.colors["background"])
        self._draw_header("PC ONLINE", self.colors["online"])

        pc_name = self._fit_chars(str(stats.get("pc_name") or "Unknown PC"), 22)
        self._text("PC", 16, 51, self.font_tiny, self.colors["muted"])
        self._text(self._fit_text(pc_name, self.font_small, 400), 44, 49, self.font_small)

        cpu = stats.get("cpu") or {}
        ram = stats.get("ram") or {}
        gpu = stats.get("gpu") or {}
        network = stats.get("network") or {}
        disk = stats.get("disk") or {}

        col_w = 216
        box_h = 43
        left_x = 16
        right_x = 248
        y = 73
        row_gap = 49

        self._metric_box(
            left_x,
            y,
            col_w,
            box_h,
            "CPU",
            f"{self._percent(cpu.get('usage'))}  Temp {self._temp(cpu.get('temp'))}",
            self.colors["cpu"],
        )
        self._metric_box(
            right_x,
            y,
            col_w,
            box_h,
            "RAM",
            self._gb_pair(ram.get("used_gb"), ram.get("total_gb")),
            self.colors["accent"],
            header_detail=self._percent(ram.get("percent")),
        )

        y += row_gap
        gpu_name = self._fit_chars(str(gpu.get("name") or "GPU N/A"), 22)
        self._metric_box(
            left_x,
            y,
            col_w,
            box_h,
            "GPU",
            f"{self._percent(gpu.get('usage'))}  Temp {self._temp(gpu.get('temp'))}",
            self.colors["gpu"],
            header_detail=gpu_name,
        )
        self._metric_box(
            right_x,
            y,
            col_w,
            box_h,
            "VRAM",
            self._gb_pair(gpu.get("vram_used_gb"), gpu.get("vram_total_gb")),
            self.colors["gpu"],
        )

        y += row_gap
        self._metric_box(
            left_x,
            y,
            col_w,
            box_h,
            "NETWORK",
            f"UP {self._speed(network.get('upload_kbps'))}",
            self.colors["accent"],
            header_detail=f"DN {self._speed(network.get('download_kbps'))}",
            value_font=self.font_small,
        )
        self._metric_box(
            right_x,
            y,
            col_w,
            box_h,
            "DISK",
            f"{self._percent(disk.get('percent'))} used",
            self.colors["muted"],
        )

        self._draw_trends(list(cpu_history), list(gpu_history), x=16, y=224, w=448, h=82)
        self._flush()

    def render_offline(self, error: str) -> None:
        """Render a retry screen when the PC API cannot be reached."""
        self.screen.fill(self.colors["background"])
        self._draw_header("PC OFFLINE", self.colors["offline"])

        self._text("Last error:", 18, 78, self.font_body, self.colors["muted"])
        wrapped = self._wrap_text(error or "Unknown error", self.font_small, 430, max_lines=5)
        y = 108
        for line in wrapped:
            self._text(line, 18, y, self.font_small, self.colors["text"])
            y += 22

        self._text("Retrying...", 18, 246, self.font_status, self.colors["accent"])
        self._flush()

    def close(self) -> None:
        pygame.quit()

    def _flush(self) -> None:
        if not self.direct_framebuffer:
            pygame.display.flip()
            return

        frame = self._surface_to_rgb565_le(self.screen)
        with open(self.framebuffer, "r+b", buffering=0) as framebuffer_file:
            framebuffer_file.write(frame)

    def _surface_to_rgb565_le(self, surface: pygame.Surface) -> bytes:
        rgb_bytes = pygame.image.tostring(surface, "RGB")
        rgb565 = bytearray((len(rgb_bytes) // 3) * 2)
        output_index = 0
        for index in range(0, len(rgb_bytes), 3):
            red = rgb_bytes[index]
            green = rgb_bytes[index + 1]
            blue = rgb_bytes[index + 2]
            value = ((red & 0xF8) << 8) | ((green & 0xFC) << 3) | (blue >> 3)
            rgb565[output_index] = value & 0xFF
            rgb565[output_index + 1] = (value >> 8) & 0xFF
            output_index += 2
        return bytes(rgb565)

    def _draw_header(self, status: str, status_color: Color) -> None:
        pygame.draw.rect(self.screen, self.colors["panel"], (0, 0, self.width, 44))
        pygame.draw.line(self.screen, self.colors["border"], (0, 43), (self.width, 43), 1)
        self._text("TinySysPanel", 14, 4, self.font_title, self.colors["text"])

        status_text_color = (8, 12, 16) if status_color == self.colors["online"] else (255, 255, 255)
        status_surface = self.font_status.render(status, True, status_text_color)
        pill_w = status_surface.get_width() + 24
        pill_h = 30
        pill_x = self.width - pill_w - 12
        pill_y = 7
        pygame.draw.rect(
            self.screen,
            self.colors["status_bg"],
            (pill_x - 2, pill_y - 2, pill_w + 4, pill_h + 4),
            border_radius=8,
        )
        pygame.draw.rect(
            self.screen,
            status_color,
            (pill_x, pill_y, pill_w, pill_h),
            border_radius=7,
        )
        self.screen.blit(status_surface, (pill_x + 12, pill_y + 4))

    def _metric_box(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        label: str,
        value: str,
        accent: Color,
        header_detail: Optional[str] = None,
        value_font: Optional[pygame.font.Font] = None,
    ) -> None:
        value_font = value_font or self.font_body
        pygame.draw.rect(self.screen, self.colors["panel"], (x, y, w, h), border_radius=6)
        pygame.draw.rect(
            self.screen,
            self.colors["border"],
            (x, y, w, h),
            width=1,
            border_radius=6,
        )
        pygame.draw.rect(self.screen, accent, (x, y + 7, 3, h - 14), border_radius=2)
        self._text(label, x + 10, y + 5, self.font_tiny, self.colors["muted"])

        if header_detail:
            detail = self._fit_text(header_detail, self.font_tiny, w - 82)
            detail_surface = self.font_tiny.render(detail, True, self.colors["muted"])
            self.screen.blit(detail_surface, (x + w - detail_surface.get_width() - 9, y + 5))

        fitted_value = self._fit_text(value, value_font, w - 20)
        self._text(fitted_value, x + 10, y + 20, value_font, self.colors["text"])

    def _draw_trends(
        self,
        cpu_history: List[Optional[float]],
        gpu_history: List[Optional[float]],
        x: int,
        y: int,
        w: int,
        h: int,
    ) -> None:
        pygame.draw.rect(self.screen, self.colors["panel"], (x, y, w, h), border_radius=6)
        pygame.draw.rect(
            self.screen,
            self.colors["border"],
            (x, y, w, h),
            width=1,
            border_radius=6,
        )
        self._text("CPU / GPU Trend", x + 12, y + 7, self.font_small, self.colors["muted"])
        self._legend_item("CPU", x + w - 92, y + 10, self.colors["cpu"])
        self._legend_item("GPU", x + w - 48, y + 10, self.colors["gpu"])

        graph_x = x + 32
        graph_y = y + 32
        graph_w = w - 44
        graph_h = h - 42
        self._text("100", x + 9, graph_y - 3, self.font_tiny, self.colors["muted"])
        self._text("50", x + 15, graph_y + graph_h // 2 - 7, self.font_tiny, self.colors["muted"])
        self._text("0", x + 21, graph_y + graph_h - 12, self.font_tiny, self.colors["muted"])
        pygame.draw.rect(
            self.screen,
            self.colors["graph_border"],
            (graph_x, graph_y, graph_w, graph_h),
            width=1,
        )
        pygame.draw.line(
            self.screen,
            self.colors["grid"],
            (graph_x, graph_y + graph_h),
            (graph_x + graph_w, graph_y + graph_h),
            1,
        )
        pygame.draw.line(
            self.screen,
            self.colors["grid"],
            (graph_x, graph_y + graph_h // 2),
            (graph_x + graph_w, graph_y + graph_h // 2),
            1,
        )

        self._draw_series(cpu_history, graph_x, graph_y, graph_w, graph_h, self.colors["cpu"])
        self._draw_series(gpu_history, graph_x, graph_y, graph_w, graph_h, self.colors["gpu"])

    def _legend_item(self, label: str, x: int, y: int, color: Color) -> None:
        pygame.draw.rect(self.screen, color, (x, y + 3, 8, 8), border_radius=2)
        self._text(label, x + 11, y, self.font_tiny, self.colors["muted"])

    def _draw_series(
        self,
        values: List[Optional[float]],
        x: int,
        y: int,
        w: int,
        h: int,
        color: Color,
    ) -> None:
        clean_values = values[-60:]
        if len(clean_values) < 2:
            return

        points: List[Tuple[int, int]] = []
        max_index = max(len(clean_values) - 1, 1)
        for index, value in enumerate(clean_values):
            if value is None:
                points = []
                continue
            pct = max(0.0, min(float(value), 100.0))
            px = x + int((index / max_index) * w)
            py = y + h - int((pct / 100.0) * h)
            points.append((px, py))
            if len(points) >= 2:
                pygame.draw.line(self.screen, color, points[-2], points[-1], 2)

    def _text(
        self,
        text: str,
        x: int,
        y: int,
        font: pygame.font.Font,
        color: Optional[Color] = None,
    ) -> None:
        surface = font.render(str(text), True, color or self.colors["text"])
        self.screen.blit(surface, (x, y))

    def _font(self, size: int, bold: bool = False) -> pygame.font.Font:
        font = pygame.font.SysFont("DejaVu Sans", size, bold=bold)
        if font is None:
            font = pygame.font.Font(None, size)
        return font

    def _build_theme(self, theme: str) -> Dict[str, Color]:
        if theme.lower() == "light":
            return {
                "background": (236, 239, 241),
                "panel": (222, 229, 232),
                "text": (22, 27, 30),
                "muted": (81, 94, 102),
                "online": (24, 148, 90),
                "offline": (197, 61, 61),
                "accent": (35, 112, 171),
                "cpu": (20, 130, 165),
                "gpu": (196, 126, 31),
                "grid": (181, 192, 198),
                "border": (190, 201, 207),
                "graph_border": (159, 172, 180),
                "status_bg": (232, 237, 240),
            }

        return {
            "background": (8, 12, 16),
            "panel": (20, 27, 34),
            "text": (235, 241, 245),
            "muted": (142, 156, 166),
            "online": (72, 214, 143),
            "offline": (255, 91, 91),
            "accent": (99, 179, 237),
            "cpu": (81, 196, 211),
            "gpu": (245, 174, 78),
            "grid": (47, 59, 68),
            "border": (54, 67, 78),
            "graph_border": (76, 91, 104),
            "status_bg": (11, 18, 24),
        }

    def _fit_chars(self, text: str, max_chars: int) -> str:
        text = str(text)
        if len(text) <= max_chars:
            return text
        if max_chars <= 3:
            return text[:max_chars]
        return text[: max_chars - 3] + "..."

    def _fit_text(self, text: str, font: pygame.font.Font, max_width: int) -> str:
        if font.size(text)[0] <= max_width:
            return text
        suffix = "..."
        shortened = text
        while shortened and font.size(shortened + suffix)[0] > max_width:
            shortened = shortened[:-1]
        return shortened + suffix if shortened else suffix

    def _wrap_text(
        self,
        text: str,
        font: pygame.font.Font,
        max_width: int,
        max_lines: int,
    ) -> List[str]:
        words = str(text).split()
        lines: List[str] = []
        current = ""
        for word in words:
            if font.size(word)[0] > max_width:
                word = self._fit_text(word, font, max_width)
            candidate = word if not current else f"{current} {word}"
            if font.size(candidate)[0] <= max_width:
                current = candidate
                continue
            if current:
                lines.append(current)
            current = word
            if len(lines) >= max_lines:
                break
        if current and len(lines) < max_lines:
            lines.append(current)
        if not lines:
            lines.append(self._fit_text(str(text), font, max_width))
        return lines[:max_lines]

    def _percent(self, value: Any) -> str:
        number = self._number_or_none(value)
        return "N/A" if number is None else f"{number:.1f}%"

    def _temp(self, value: Any) -> str:
        number = self._number_or_none(value)
        return "N/A" if number is None else f"{number:.1f}C"

    def _gb(self, value: Any) -> str:
        number = self._number_or_none(value)
        return "N/A" if number is None else f"{number:.1f}GB"

    def _gb_pair(self, used: Any, total: Any) -> str:
        used_number = self._number_or_none(used)
        total_number = self._number_or_none(total)
        if used_number is None or total_number is None:
            return "N/A / N/A GB"
        return f"{used_number:.1f} / {total_number:.1f} GB"

    def _speed(self, value: Any) -> str:
        number = self._number_or_none(value)
        if number is None:
            return "N/A"
        if abs(number) >= 1000:
            return f"{number / 1000:.1f} Mbps"
        return f"{number:.1f} Kbps"

    def _number_or_none(self, value: Any) -> Optional[float]:
        try:
            if value is None:
                return None
            return float(value)
        except (TypeError, ValueError):
            return None
