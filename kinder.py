#!/usr/bin/env python3
"""Сладкая дорожка из Kinder и Bueno к главному призу. Запуск: python3 kinder.py."""

import argparse
import math
import os
import shutil
import sys
import time
from contextlib import contextmanager


ESC = "\033["
TRAVEL_START = 1.0
TRAVEL_END = 12.0
OPEN_START = 12.6
OPEN_END = 15.2
LOOP_SECONDS = 28.0
EGG = (
    "    .---.",
    "  .'     '.",
    " /  Kinder \\",
    "| SURPRISE |",
    "|~~~~~~~~~~|",
    " \\  _  _  /",
    "  '.___.'",
)
SMALL_EGG = ("  .---.", " /Kinder\\", "|SURPRISE|", "|~~~~~~~|", " \\_____/")
BUENO = (".---------------.", "| Kinder bueno  |", "'---------------'", "   [##][##][##]", "    ''  ''  ''")
SMALL_BUENO = ("[Kinder bueno]", " [##][##][##]", "  ''  ''  ''")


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

    def sprite(self, x, y, lines, color):
        for row, line in enumerate(lines):
            start = len(line) - len(line.lstrip())
            end = len(line.rstrip())

            for column in range(start, end):
                self.put(x + column, y + row, line[column], color)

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


class SweetTrail:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.compact = width < 70 or height < 26
        self.count = 6 if width >= 110 else 4 if width >= 70 else 3
        self.prize_x = width - 9 if width < 70 else width - 12
        self.box_top = height // 2
        first = 6 if self.compact else 8
        last = width - 23 if width < 70 else width - 29
        high = 8 if self.compact else 10
        low = height - 6
        self.stops = [
            (round(first + (last - first) * index / (self.count - 1)), low if index % 2 == 0 else high)
            for index in range(self.count)
        ]
        self.goal = (self.prize_x, self.box_top + 5)
        self.path, self.distances = self.make_path([(1, low + 1), *self.stops, self.goal])
        self.total_distance = self.path[-1][2]

    @staticmethod
    def make_path(nodes):
        x, y = nodes[0]
        path = [(x, y, 0.0)]
        distances = []

        for end_x, end_y in nodes[1:]:
            start_x, start_y = path[-1][:2]
            steps = max(abs(end_x - start_x), abs(end_y - start_y), 1)

            for step in range(1, steps + 1):
                x = round(start_x + (end_x - start_x) * step / steps)
                y = round(start_y + (end_y - start_y) * step / steps)
                previous_x, previous_y, distance = path[-1]
                distance += math.hypot(x - previous_x, (y - previous_y) * 2)
                path.append((x, y, distance))

            distances.append(path[-1][2])

        return path, distances

    def draw_path(self, canvas, phase, traveled):
        revealed = smoothstep(0, TRAVEL_START, phase) * self.total_distance

        for index, (x, y, distance) in enumerate(self.path):
            if distance > revealed:
                break

            glow = abs(distance - traveled)
            shade = 222 if glow < 5 else 178 if distance <= traveled else 95
            char = ":" if index % 3 == 0 else "."
            canvas.put(x, y, char, shade)

            if glow < 4 and index % 4 == 0:
                canvas.put(x, y - 1, ".", 137)

        for index, ((x, y), distance) in enumerate(zip(self.stops, self.distances)):
            passed = traveled >= distance
            canvas.put(x, y, "o", 222 if passed else 137)
            canvas.text(x - 1, y + 1, f"{index + 1:02d}", 180 if passed else 60)

        canvas.text(1, self.height - 4, "СТАРТ", 137)

    def draw_egg(self, canvas, x, y, glow):
        sprite = SMALL_EGG if self.compact else EGG
        left = x - max(map(len, sprite)) // 2
        top = y - len(sprite) - 1

        for row, line in enumerate(sprite):
            shade = 231 if row < (3 if self.compact else 4) else 196
            canvas.text(left, top + row, line, shade)

            if "Kinder" in line:
                column = line.index("Kinder")
                canvas.text(left + column + 1, top + row, "inder", 203 if glow > 0.5 else 196)

            if "SURPRISE" in line:
                column = line.index("SURPRISE")

                for letter, char in enumerate("SURPRISE"):
                    canvas.put(left + column + letter, top + row, char, (81, 220, 203, 40)[letter % 4])

    def draw_bueno(self, canvas, x, y, glow):
        sprite = SMALL_BUENO if self.compact else BUENO
        left = x - max(map(len, sprite)) // 2
        top = y - len(sprite) - 2

        for row, line in enumerate(sprite):
            shade = 196 if row < (1 if self.compact else 3) else 173
            canvas.text(left, top + row, line, shade)

            if "Kinder bueno" in line:
                column = line.index("Kinder bueno")
                canvas.text(left + column, top + row, "Kinder", 231)
                canvas.text(left + column + 1, top + row, "inder", 196)
                canvas.text(left + column + 7, top + row, "bueno", 223 if glow > 0.5 else 180)

            for column, char in enumerate(line):
                if char == "#":
                    canvas.put(left + column, top + row, char, 222 if glow > 0.7 else 137)

    def draw_prize(self, canvas, now, opening):
        center = self.prize_x
        body_width = 13 if self.compact else 17
        half = body_width // 2
        lift = round((2 if self.compact else 4) * opening)
        lid_y = self.box_top - lift
        bow = ("  __   __", " /  \\ /  \\", " \\___X___/")
        canvas.sprite(center - 5, lid_y - 3, bow, 222)
        canvas.text(center - half, lid_y, "." + "-" * (body_width - 2) + ".", 223)

        if lift >= 2:
            canvas.text(center - 5, self.box_top - 1, "(K)", 231)
            canvas.put(center - 4, self.box_top - 1, "K", 196)
            canvas.text(center + 1, self.box_top - 1, "[##]", 173)

            if lift >= 3:
                canvas.put(center - 3, self.box_top - 2, "o", 231)
                canvas.put(center + 3, self.box_top - 2, "o", 203)

            if lift >= 4:
                canvas.put(center, self.box_top - 3, "*", 220)

        for row in range(4):
            edge = "+" if row in (0, 3) else "|"
            fill = "-" if row == 0 else "_" if row == 3 else " "
            line = edge + fill * (body_width - 2) + edge
            canvas.text(center - half, self.box_top + 1 + row, line, 196)
            canvas.put(center, self.box_top + 1 + row, "|", 222)

        canvas.text(center - 3, self.box_top + 3, "KINDER", 231)
        label = "ГЛАВНЫЙ ПРИЗ"
        canvas.text(center - len(label) // 2, self.box_top + 7, label, 223)

        if opening > 0.95 and math.sin(now * 3) > 0:
            canvas.put(center - half - 2, self.box_top + 2, "+", 222)
            canvas.put(center + half + 2, self.box_top + 1, "+", 222)

    def draw_confetti(self, canvas, now):
        colors = (196, 203, 220, 231, 173, 51)
        glyphs = ("*", "+", "'", "o", ".")

        for particle in range(40):
            seed = particle * 0.61803398875 % 1
            age = (now - OPEN_END + particle * 0.13) % 4.5
            x = self.prize_x + round((seed - 0.5) * 9 * age)
            y = self.box_top - 3 + round((-3 - seed * 2) * age + 1.15 * age * age)

            if 3 <= y < self.height - 3:
                canvas.put(x, y, glyphs[particle % len(glyphs)], colors[particle % len(colors)])

    def frame(self, now, loop=False):
        canvas = Canvas(self.width, self.height)

        if self.width < 52 or self.height < 22:
            canvas.center(self.height // 2, "Нужно окно хотя бы 52 x 22", 223)
            return canvas

        phase = now % LOOP_SECONDS if loop else now
        progress = smoothstep(TRAVEL_START, TRAVEL_END, phase)
        traveled = self.total_distance * progress
        opening = smoothstep(OPEN_START, OPEN_END, phase)
        closing = loop and phase > LOOP_SECONDS - 4

        if closing:
            opening *= 1 - smoothstep(LOOP_SECONDS - 4, LOOP_SECONDS - 1, phase)

        self.draw_path(canvas, phase, traveled)

        if opening > 0.95:
            self.draw_confetti(canvas, now)

        for index, (x, y) in enumerate(self.stops):
            glow = math.exp(-((traveled - self.distances[index]) / 6) ** 2)
            bounce = round(max(0, math.sin(now * 5)) * glow)

            if index % 2:
                self.draw_bueno(canvas, x, y - bounce, glow)
            else:
                self.draw_egg(canvas, x, y - bounce, glow)

        self.draw_prize(canvas, now, opening)
        runner = min(self.path, key=lambda point: abs(point[2] - traveled))
        canvas.put(runner[0], runner[1], "*", 231)

        if closing:
            title = "Н О В Ы Й   С Л А Д К И Й   Р А У Н Д"
            caption = "Новая дорожка, новый сюрприз..."
        elif opening > 0.95:
            title = "С Л А Д К А Я   П О Б Е Д А"
            caption = "Главный приз — твой!"
        elif phase >= OPEN_START:
            title = "О Т К Р Ы В А Е М   П О Д А Р О К"
            caption = "Самое сладкое — впереди..."
        else:
            title = "С Л А Д К А Я   Д О Р О Ж К А"
            caption = "Следуй за огоньком к главному призу"

        canvas.center(1, title, 223)
        canvas.center(self.height - 2, caption, 180)
        canvas.center(self.height - 1, "[ Ctrl+C - выход ]", 60)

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
    parser.add_argument("--preview", action="store_true", help="Напечатать дорожку с открытым подарком")
    parser.add_argument("--loop", action="store_true", help="Повторять дорожку и открытие главного приза")
    args = parser.parse_args()

    if not 1 <= args.fps <= 60:
        parser.error("--fps должен быть от 1 до 60")

    if args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0):
        parser.error("--duration должен быть конечным положительным числом")

    size = shutil.get_terminal_size((100, 34))
    scene = SweetTrail(max(1, size.columns - 1), max(1, size.lines - 1))
    interactive = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"

    if not args.preview and not interactive:
        print(
            "Показан один кадр: вывод не распознан как терминал.\n"
            "Для анимации откройте вкладку Terminal и выполните: python3 kinder.py",
            file=sys.stderr,
        )

    if args.preview or not interactive:
        print(scene.frame(OPEN_END + 1).render(color=False))
        return

    color = not args.no_color and "NO_COLOR" not in os.environ
    start = time.monotonic()

    try:
        with terminal_screen(color):
            while True:
                now = time.monotonic()

                if args.duration is not None and now - start >= args.duration:
                    break

                size = shutil.get_terminal_size((100, 34))
                width, height = max(1, size.columns - 1), max(1, size.lines - 1)

                if (width, height) != (scene.width, scene.height):
                    scene = SweetTrail(width, height)
                    sys.stdout.write(f"{ESC}2J")

                sys.stdout.write(f"{ESC}H{scene.frame(now - start, args.loop).render(color)}")
                sys.stdout.flush()
                time.sleep(max(0, 1 / args.fps - (time.monotonic() - now)))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
