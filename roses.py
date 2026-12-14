#!/usr/bin/env python3
"""Розы из вихря лепестков в терминале. Запуск: python3 roses.py."""

import argparse
import math
import os
import shutil
import sys
import time
from contextlib import contextmanager


ESC = "\033["
PALETTES = ((88, 196, 210), (89, 197, 217), (95, 204, 224), (88, 160, 203), (89, 203, 217))
ROSE = (
    "    .-'''-.",
    "  .'  .-.  '.",
    " /  .'(@)'.  \\",
    "|  /`-...-'\\  |",
    " \\ '.     .' /",
    "  '. '---' .'",
    "    '-...-'",
)
SMALL_ROSE = (
    "  .-.-.",
    " / .@. \\",
    "( (   ) )",
    " \\ `-' /",
    "  '---'",
)
FORMATION_SECONDS = 10.0
LOOP_SECONDS = 26.0
DISSOLVE_SECONDS = 4.0


def smoothstep(start, end, value):
    progress = min(1, max(0, (value - start) / (end - start)))

    return progress * progress * (3 - 2 * progress)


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

    def stem(self, x, y, end_x, end_y, color):
        previous = x

        for row in range(y, end_y + 1):
            column = round(x + (end_x - x) * (row - y) / max(1, end_y - y))
            char = "|" if column == previous else "\\" if column > previous else "/"
            self.put(column, row, char, color)
            previous = column

    def render(self, color=True):
        output = []
        previous = None

        for row in self.cells:
            for char, shade in row:
                if color and shade != previous:
                    output.append(f"{ESC}38;5;{shade}m")
                    previous = shade

                output.append(char)

            output.append("\n")

        return "".join(output).rstrip("\n")


class Bouquet:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.center = width // 2
        self.compact = width < 56 or height < 26
        self.small = width < 40 or height < 22
        self.art_height = min(26, height - 6)
        self.top = 3 + (height - 6 - self.art_height) // 2

        if self.small:
            self.flowers = ((-7, 1, 0), (7, 1, 1), (0, 0, 2))
        elif self.compact:
            self.flowers = ((-10, 2, 0), (10, 2, 1), (0, 0, 2), (-5, 5, 3), (5, 5, 4))
        else:
            self.flowers = ((-14, 3, 0), (14, 3, 1), (0, 0, 2), (-7, 7, 3), (7, 7, 4))

        if width >= 32 and height >= 20:
            self.prepare_layers()

    def prepare_layers(self):
        stems = Canvas(self.width, self.height)
        wrapping = Canvas(self.width, self.height)
        blooms = Canvas(self.width, self.height)
        bloom_height = len(SMALL_ROSE if self.compact else ROSE)
        tie_y = self.top + self.art_height - 4

        for dx, dy, palette in self.flowers:
            x, y = self.center + dx, self.top + dy
            stems.stem(x, y + bloom_height, self.center, tie_y, 28 + palette % 2 * 6)

        self.draw_leaves(stems, self.center, self.top, self.compact)

        for dx, dy, palette in self.flowers:
            stems.text(self.center + dx - 1, self.top + dy + bloom_height, "\\|/", 34)
            self.draw_rose(blooms, self.center + dx, self.top + dy, PALETTES[palette], self.compact)

        self.draw_wrapping(wrapping, self.center, self.top, self.art_height, self.compact)
        self.stems = self.layer_cells(stems)
        self.wrapping = self.layer_cells(wrapping, include_spaces=True)
        self.blooms = []

        for index, (x, y, char, shade) in enumerate(self.layer_cells(blooms, include_spaces=True)):
            seed = (index * 0.61803398875) % 1
            distances = [
                math.hypot((x - self.center - dx) / 7, (y - self.top - dy - 2) / 3)
                for dx, dy, _ in self.flowers
            ]
            flower = min(range(len(distances)), key=distances.__getitem__)
            delay = 0.4 + flower * 0.22 + min(1.5, distances[flower]) * 1.1 + seed * 0.35
            self.blooms.append((x, y, char, shade, seed, index % 3, delay))

    @staticmethod
    def layer_cells(canvas, include_spaces=False):
        return [
            (x, y, char, shade)
            for y, row in enumerate(canvas.cells)
            for x, (char, shade) in enumerate(row)
            if shade != 252 and (char != " " or include_spaces)
        ]

    def draw_rose(self, canvas, x, y, palette, compact):
        sprite = SMALL_ROSE if compact else ROSE
        half = max(len(line) for line in sprite) // 2
        deep, body, highlight = palette

        for row, line in enumerate(sprite):
            start = len(line) - len(line.lstrip())
            end = len(line.rstrip())

            for column in range(start, end):
                char = line[column]
                shade = highlight if char in ".'@" else deep if column > half + 2 else body
                canvas.put(x - half + column, y + row, char, shade)

    def draw_leaves(self, canvas, center, top, compact):
        sprigs = (
            (-12, 9, "<\\", 28),
            (10, 10, "/>", 34),
            (-8, 13, "<==\\", 35),
            (5, 14, "/==>", 28),
            (-4, 16, "<\\", 34),
            (3, 17, "/>", 35),
        ) if not compact else (
            (-8, 7, "<\\", 28),
            (6, 8, "/>", 34),
            (-5, 10, "<==\\", 35),
            (2, 11, "/==>", 28),
        )

        for dx, dy, text, shade in sprigs:
            canvas.text(center + dx, top + dy, text, shade)

    def draw_wrapping(self, canvas, center, top, height, compact):
        start = 8 if compact else 12
        opening = 10 if compact else 14

        for row in range(start, height):
            progress = (row - start) / max(1, height - start - 1)
            half = round(opening * (1 - progress) + 2 * progress)
            y = top + row
            canvas.put(center - half, y, "\\", 180)
            canvas.put(center + half, y, "/", 223)

            if row > start + 1:
                canvas.put(center - half + 2, y, "\\", 95)
                canvas.put(center + half - 2, y, "/", 137)

        ribbon = ("  __   __", " /  \\ /  \\", " \\___X___/", "    / \\", "   /   \\")

        for row, text in enumerate(ribbon):
            canvas.text(center - 5, top + height - 5 + row, text, 222)

    def draw_ambient_petals(self, canvas, now, center):
        for petal in range(8):
            age = (now * 0.10 + petal * 0.137) % 1
            side = -1 if petal % 2 else 1
            distance = (12 if self.compact else 22) + round(math.sin(now * 0.5 + petal) * 2)
            x = center + side * distance
            y = self.top + int(age * self.art_height)
            canvas.put(x, y, "'" if petal % 3 else ".", 203 if petal % 2 else 217)

            if math.sin(now * 1.3 + petal) > 0.8:
                canvas.put(x + side * 2, y - 1, "+", 180)

    def draw_vortex(self, canvas, now, formation, sway):
        radius_x = min(self.width * 0.44, 34)
        radius_y = max(3, (min(self.art_height, self.height - 8) - 2) / 2)
        orbit_y = self.top + radius_y + 1
        flying = []
        settled = []

        for x, y, char, shade, seed, arm, delay in self.blooms:
            progress = min(1, max(0, (formation - delay) / 4.7))

            if progress >= 1:
                settled.append((x + sway, y, char, shade))
                continue

            if char == " ":
                continue

            attraction = smoothstep(0, 1, progress)
            radius = (0.25 + seed * 0.75) * (1 - progress) ** 1.5
            angle = now * 3.1 + seed * math.tau * 1.8 + arm * math.tau / 3
            angle += (1 - progress) * math.tau * 1.4
            center_x = self.center + (x + sway - self.center) * attraction
            center_y = orbit_y + (y - orbit_y) * attraction
            px = round(center_x + math.cos(angle) * radius_x * radius)
            py = round(center_y + math.sin(angle) * radius_y * radius)

            if progress < 0.85:
                tx = round(center_x + math.cos(angle - 0.13) * radius_x * radius)
                ty = round(center_y + math.sin(angle - 0.13) * radius_y * radius)
                canvas.put(tx, ty, ".", 95 if seed > 0.8 else 89)

            glyph = char if progress > 0.94 else "*" if seed > 0.9 else "'" if seed > 0.5 else "."
            flying.append((px, py, glyph, 222 if seed > 0.94 else shade))

        for x, y, char, shade in flying:
            canvas.put(x, y, char, shade)

        return settled

    def reveal_layer(self, canvas, cells, progress, first_row, sway):
        if progress <= 0:
            return

        last_row = self.top + self.art_height - 1

        for x, y, char, shade in cells:
            threshold = max(0, (y - first_row) / max(1, last_row - first_row))

            if progress >= threshold:
                canvas.put(x + sway, y, char, shade)

    def frame(self, now, loop=False):
        canvas = Canvas(self.width, self.height)

        if self.width < 32 or self.height < 20:
            canvas.center(self.height // 2, "Нужно окно хотя бы 32 x 20", 217)
            return canvas

        phase = now % LOOP_SECONDS if loop else now
        dissolving = loop and phase >= LOOP_SECONDS - DISSOLVE_SECONDS
        formation = phase

        if dissolving:
            formation = (LOOP_SECONDS - phase) * FORMATION_SECONDS / DISSOLVE_SECONDS

        sway = round(math.sin(now * 0.9) * 0.8 * smoothstep(7, FORMATION_SECONDS, formation))
        self.draw_ambient_petals(canvas, now, self.center + sway)
        settled = self.draw_vortex(canvas, now, formation, sway)

        self.reveal_layer(canvas, self.stems, smoothstep(6.2, 8.8, formation), self.top + 6, sway)
        wrapping_top = self.top + (8 if self.compact else 12)
        self.reveal_layer(
            canvas, self.wrapping, smoothstep(8.1, FORMATION_SECONDS, formation), wrapping_top, sway
        )

        glint_x = self.center + math.sin(now * 0.5) * 24

        for x, y, char, shade in settled:
            if formation >= FORMATION_SECONDS and char in ".'@" and abs(x - glint_x) < 0.7:
                shade = 224

            canvas.put(x, y, char, shade)

        if dissolving or formation < 4:
            title = "В И Х Р Ь   Л Е П Е С Т К О В"
        elif formation < FORMATION_SECONDS:
            title = "Р О З Ы   Р А С Ц В Е Т А Ю Т"
        else:
            title = "Б У К Е Т   Р О З"

        canvas.center(1, title, 217)

        if formation >= FORMATION_SECONDS:
            canvas.center(self.height - 2, "Для тебя", 223)

        canvas.center(self.height - 1, "[ Ctrl+C - выход ]", 95)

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
    parser.add_argument("--loop", action="store_true", help="Повторять появление роз из вихря")
    args = parser.parse_args()

    if not 1 <= args.fps <= 60:
        parser.error("--fps должен быть от 1 до 60")

    if args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0):
        parser.error("--duration должен быть конечным положительным числом")

    size = shutil.get_terminal_size((80, 32))
    bouquet = Bouquet(max(1, size.columns - 1), max(1, size.lines - 1))
    interactive = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"

    if not args.preview and not interactive:
        print(
            "Показан один кадр: вывод не распознан как терминал.\n"
            "Для анимации откройте вкладку Terminal и выполните: python3 roses.py",
            file=sys.stderr,
        )

    if args.preview or not interactive:
        print(bouquet.frame(FORMATION_SECONDS + 1).render(color=False))
        return

    color = not args.no_color and "NO_COLOR" not in os.environ
    start = time.monotonic()

    try:
        with terminal_screen(color):
            while True:
                now = time.monotonic()

                if args.duration is not None and now - start >= args.duration:
                    break

                size = shutil.get_terminal_size((80, 32))
                width, height = max(1, size.columns - 1), max(1, size.lines - 1)

                if (width, height) != (bouquet.width, bouquet.height):
                    bouquet = Bouquet(width, height)
                    sys.stdout.write(f"{ESC}2J")

                sys.stdout.write(f"{ESC}H{bouquet.frame(now - start, args.loop).render(color)}")
                sys.stdout.flush()
                time.sleep(max(0, 1 / args.fps - (time.monotonic() - now)))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
