#!/usr/bin/env python3

import argparse
import math
import os
import random
import shutil
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass


ESC = "\033["
LIGHTS = ((196, 88), (220, 136), (51, 30), (201, 90), (231, 103))


class Canvas:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.cells = [[(" ", 252) for _ in range(width)] for _ in range(height)]

    def put(self, x, y, char, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.cells[y][x] = (char, color)

    def text(self, x, y, text, color):
        for offset, char in enumerate(text):
            self.put(x + offset, y, char, color)

    def center(self, y, text, color):
        text = text[: self.width]
        self.text((self.width - len(text)) // 2, y, text, color)

    def render(self, color=True):
        output = []
        previous_color = None

        for row in self.cells:
            for char, shade in row:
                if color and shade != previous_color:
                    output.append(f"{ESC}38;5;{shade}m")
                    previous_color = shade

                output.append(char)

            output.append("\n")

        return "".join(output).rstrip("\n")


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    phase: float
    char: str


class WinterNight:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.random = random.Random(12)
        self.elapsed = 0.0
        self.wind = 10.0
        self.flakes = [
            self.make_flake(self.random.uniform(0, height))
            for _ in range(max(24, width * height // 14))
        ]

    def make_flake(self, y):
        return Snowflake(
            x=self.random.uniform(0, self.width),
            y=y,
            speed=self.random.uniform(3.0, 9.0),
            phase=self.random.uniform(0, math.tau),
            char=self.random.choice((".", ".", "+", "*")),
        )

    def advance(self, seconds):
        self.elapsed += seconds
        self.wind = 10 + 16 * math.sin(self.elapsed * 0.55) + 5 * math.sin(self.elapsed * 1.6)

        for index, flake in enumerate(self.flakes):
            turbulence = math.sin(self.elapsed * 2 + flake.phase) * 2
            flake.x = (flake.x + (self.wind * flake.speed / 6 + turbulence) * seconds) % self.width
            flake.y += flake.speed * (1 + abs(self.wind) / 40) * seconds

            if flake.y >= self.height:
                self.flakes[index] = self.make_flake(-1)

    def draw_snow(self, canvas, ground, foreground):
        for flake in self.flakes:
            nearby = flake.speed > 7

            if nearby != foreground:
                continue

            x, y = int(flake.x), int(flake.y)

            if not 3 <= y < ground:
                continue

            char = flake.char
            shade = 189 if nearby else 103 if flake.speed > 5 else 60

            if abs(self.wind) > 14 and nearby:
                char = "\\" if self.wind > 0 else "/"
                trail = -1 if self.wind > 0 else 1

                if y > 3:
                    canvas.put((x + trail) % self.width, y - 1, ".", 103)

            canvas.put(x, y, char, shade)

    def draw_house(self, canvas, now, ground):
        half = min(15, max(8, self.width // 6))
        right = self.width - 3
        left = right - half * 2
        center = left + half
        base = ground - 2
        wall_height = 9 if self.height >= 24 else 7
        wall_top = base - wall_height + 1
        divider = wall_top + wall_height // 2
        roof_height = min(5, max(2, wall_top - 3))
        roof_top = wall_top - roof_height
        chimney_x = center + half // 2
        chimney_top = max(3, roof_top - 2)

        for puff in range(4):
            age = (now * 0.9 + puff) % 4.5
            x = chimney_x + 1 + round(age * self.wind / 12 + math.sin(now + puff))
            y = chimney_top - 1 - int(age)

            if y >= 3:
                canvas.text(x, y, "~" if age < 2 else "(~)", 103 if age < 2 else 60)

        canvas.text(chimney_x, chimney_top, "_==_", 137)

        for y in range(chimney_top + 1, wall_top):
            canvas.text(chimney_x, y, "|::|", 95)

        for row in range(roof_height):
            span = max(1, round((half + 2) * row / (roof_height - 1)))
            y = roof_top + row
            canvas.text(center - span, y, " " * (span * 2 + 1), 103)
            canvas.put(center - span, y, "/", 189)
            canvas.put(center + span, y, "\\", 189)

            for x in range(center - span + 1, center + span):
                if row == roof_height - 1 or (x + row * 3) % 7 == 0:
                    canvas.put(x, y, "_", 146)

        for y in range(wall_top, base + 1):
            for x in range(left, right + 1):
                edge = x in (left, right)
                beam = y in (wall_top, divider, base)
                char = "+" if edge and beam else "|" if edge else "-" if beam else " "
                canvas.put(x, y, char, 137 if edge else 95)

        window_width = 3 if half < 10 else 5
        margin = 2 if half < 10 else 3
        panes = "#" if half < 10 else "#|#"
        frame = "-" * (window_width - 2)
        window_lines = (f"+{frame}+", f"|{panes}|", f"+{frame}+") if wall_height == 9 else (
            f"[{panes}]", f"'{frame}'",
        )

        for floor, y in enumerate((wall_top + 1, divider + 1)):
            for side, x in enumerate((left + margin, right - margin - window_width + 1)):
                glow = 222 if math.sin(now * 1.2 + floor + side * 2) > 0 else 220

                for row, text in enumerate(window_lines):
                    for column, char in enumerate(text):
                        canvas.put(x + column, y + row, char, glow if char == "#" else 180)

        door_x = center - window_width // 2
        canvas.text(door_x, divider + 1, f"+{frame}+", 130)

        for y in range(divider + 2, base):
            canvas.text(door_x, y, "|" + " " * (window_width - 2) + "|", 130)

        canvas.put(door_x + window_width - 2, base - 1, "o", 220)
        canvas.text(center - 3, base + 1, "_/___\\_", 146)

    def draw_tree(self, canvas, now, ground):
        center = self.width // 2
        height = min(26, ground - 6, (self.width - 12) // 2)
        top = ground - height - 2
        spread = min(height + 2, (self.width - 8) // 2)
        tiers = (
            (0, round((height - 1) * 0.45), spread * 0.50),
            (round(height * 0.25), round((height - 1) * 0.73), spread * 0.76),
            (round(height * 0.50), height - 1, spread),
        )

        for row in range(height):
            half = max(
                round(1 + (size - 1) * (row - start) / max(1, end - start))
                for start, end, size in tiers
                if start <= row <= end
            )

            for dx in range(-half, half + 1):
                key = (dx * 37 + row * 71) % 101
                char = "^" if key % 6 == 0 else "," if key % 3 == 0 else "'"
                shade = (28, 34, 22)[key % 3]

                if abs(dx) == half:
                    char = "/" if dx < 0 else "\\"
                    shade = 35
                elif row > 1:
                    garland = (row + dx * 0.28) % 4.5 < 0.45

                    if garland:
                        char, shade = ".", 178

                    if (garland and key % 3 == 0) or key % 23 == 0:
                        bright, dim = LIGHTS[key % len(LIGHTS)]
                        pulse = math.sin(now * 2.8 + key * 0.7)
                        char = "*" if pulse > 0.65 else "o"
                        shade = bright if pulse > -0.25 else dim

                canvas.put(center + dx, top + row, char, shade)

        glow = 231 if math.sin(now * 3) > 0.4 else 220
        canvas.put(center, top - 1, "*", glow)
        canvas.put(center - 1, top - 1, "-", 136)
        canvas.put(center + 1, top - 1, "-", 136)
        canvas.put(center, top - 2, "+", 178)

        for y in (ground - 2, ground - 1):
            canvas.text(center - 1, y, "|#|", 130)

        gifts = (
            (center - max(12, spread - 1), 167, ("  \\|/  ", "+--+--+", "|  |  |", "+--+--+")),
            (center + max(5, spread - 7), 68, ("  _|_  ", "+--+--+", "|  |  |", "+--+--+")),
        )

        for x, shade, lines in gifts:
            for row, line in enumerate(lines):
                canvas.text(x, ground - 3 + row, line, shade)

            canvas.put(x + len(lines[-1]) // 2, ground - 1, "|", 223)

        return top, height, spread

    def draw_ornaments(self, canvas, now, top, height, spread):
        compact = height < 12
        offset = 4 if compact else max(4, round(spread * 0.25))
        sway = round(math.sin(now * 1.5) * 0.7)
        ornaments = (
            ("НТВ", -offset, height - 3 if compact else round(height * 0.40), 46),
            ("ВШЭ", offset, height - 3 if compact else round(height * 0.70), 33),
        )

        for label, dx, row, shade in ornaments:
            x, y = self.width // 2 + dx + sway, top + row
            lines = (".---.", f"({label})", "'---'") if compact else (
                " .---. ", f"( {label} )", " '---' ",
            )
            left = x - len(lines[0]) // 2

            canvas.put(x, y - 2, "|", 178)

            for line, text in enumerate(lines):
                canvas.text(left, y - 1 + line, text, shade)

            canvas.text(x - 1, y, label, 231)

    def frame(self, now):
        canvas = Canvas(self.width, self.height)

        if self.width < 36 or self.height < 18:
            canvas.center(self.height // 2, "Нужно окно хотя бы 36 x 18", 223)
            return canvas

        ground = self.height - 4

        self.draw_house(canvas, now, ground)
        self.draw_snow(canvas, ground, foreground=False)

        for x in range(self.width):
            canvas.put(x, ground, "~" if x % 9 < 3 else "_", 103)

        top, height, spread = self.draw_tree(canvas, now, ground)
        self.draw_snow(canvas, ground, foreground=True)
        self.draw_ornaments(canvas, now, top, height, spread)
        canvas.center(1, "Н О В О Г О Д Н Я Я   Н О Ч Ь", 223)
        canvas.center(ground + 2, "С Новым годом! Пусть сбываются мечты.", 223)
        canvas.center(ground + 3, "[ Ctrl+C - выход ]", 60)

        return canvas


@contextmanager
def terminal_screen(color):
    windows_mode = None

    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetStdHandle.restype = wintypes.HANDLE
        kernel.GetConsoleMode.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel.SetConsoleMode.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        handle = kernel.GetStdHandle(-11)
        mode = wintypes.DWORD()

        if kernel.GetConsoleMode(handle, ctypes.byref(mode)):
            if not kernel.SetConsoleMode(handle, mode.value | 0x0004):
                raise OSError("Не удалось включить ANSI. Запустите в Windows Terminal.")

            windows_mode = (kernel, handle, mode.value)

    try:
        sys.stdout.write(f"{ESC}?1049h{ESC}?25l{ESC}0m")

        if color:
            sys.stdout.write(f"{ESC}48;5;234m")

        sys.stdout.write(f"{ESC}2J")
        sys.stdout.flush()
        yield
    finally:
        try:
            sys.stdout.write(f"{ESC}0m{ESC}?25h{ESC}?1049l")
            sys.stdout.flush()
        finally:
            if windows_mode:
                kernel, handle, mode = windows_mode
                kernel.SetConsoleMode(handle, mode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fps", type=int, default=20, help="Кадров в секунду, 1-60 (20)")
    parser.add_argument("--duration", type=float, help="Завершить через указанное число секунд")
    parser.add_argument("--no-color", action="store_true", help="Отключить цвета")
    parser.add_argument("--preview", action="store_true", help="Напечатать один кадр")
    args = parser.parse_args()

    if not 1 <= args.fps <= 60:
        parser.error("--fps должен быть от 1 до 60")

    if args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0):
        parser.error("--duration должен быть конечным положительным числом")

    size = shutil.get_terminal_size((80, 28))
    scene = WinterNight(max(1, size.columns - 1), max(1, size.lines - 1))
    interactive = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"

    if not args.preview and not interactive:
        print(
            "Показан один кадр: вывод не распознан как терминал.\n"
            "Для анимации откройте вкладку Terminal и выполните: python3 new_year.py",
            file=sys.stderr,
        )

    if args.preview or not interactive:
        print(scene.frame(0).render(color=False))
        return

    color = not args.no_color and "NO_COLOR" not in os.environ
    start = previous = time.monotonic()

    try:
        with terminal_screen(color):
            while True:
                now = time.monotonic()

                if args.duration is not None and now - start >= args.duration:
                    break

                size = shutil.get_terminal_size((80, 28))
                width, height = max(1, size.columns - 1), max(1, size.lines - 1)

                if (width, height) != (scene.width, scene.height):
                    scene = WinterNight(width, height)
                    sys.stdout.write(f"{ESC}2J")

                scene.advance(now - previous)
                previous = now
                frame = scene.frame(now - start).render(color)
                sys.stdout.write(f"{ESC}H{frame}")
                sys.stdout.flush()
                time.sleep(max(0, 1 / args.fps - (time.monotonic() - now)))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
