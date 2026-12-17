#!/usr/bin/env python3
"""Рейс на Волгоград: облака, посадка и вечерняя Волга. Запуск: python3 volgograd.py."""

import argparse
import math
import os
import shutil
import sys
import time
from contextlib import contextmanager


ESC = "\033["
LANDING_START = 9.0
CITY_START = 17.0
TRANSITION_SECONDS = 1.5
LOOP_SECONDS = 34.0
CLOUD = ("    .--.", " .-(    ).--.", "(___.__)______)")
PLANE = (
    "           __",
    "          / /",
    "   ______/ /____________",
    " __\\ o o o o o o o o o  \\__",
    " \\_________________________>",
    "          \\  \\",
    "           \\__\\",
)
SMALL_PLANE = ("     __", " ___/o\\______", "\\____________>", "   o     o")
MONUMENT = (
    "                  /",
    "                 /",
    "                /",
    "               /",
    "              /",
    "            _/",
    "       __  /",
    "      (o)_/",
    "   ___/ |",
    "  /    /|\\__",
    "      / |   \\",
    "     / /|    \\",
    "    /_/ |____/",
    "      /___\\",
)
SMALL_MONUMENT = (
    "           /",
    "          /",
    "         /",
    "      o_/",
    "  ___/|",
    " /   /|\\__",
    "    / |   \\",
    "   /__|____\\",
)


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

    def wipe(self, other, progress, vertical=False):
        extent = self.height if vertical else self.width
        boundary = round(extent * progress)

        for y in range(self.height):
            for x in range(self.width):
                revealed = y >= self.height - boundary if vertical else x < boundary

                if revealed:
                    self.cells[y][x] = other.cells[y][x]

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


class FlightToVolgograd:
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def draw_sky(self, canvas, now):
        for star in range(self.width // 3):
            x = (star * 37 + 11) % self.width
            y = 3 + (star * 7 + 3) % max(1, self.height // 2 - 3)
            bright = math.sin(now * 0.8 + star * 1.7) > 0.8
            canvas.put(x, y, "+" if bright else ".", 189 if bright else 60)

        canvas.sprite(self.width - 13, 3, (" .-.", "(   )", " '-'"), 223)

    def draw_clouds(self, canvas, now, nearby=False):
        count = 2 if nearby else 4
        speed = 8 if nearby else 3

        for cloud in range(count):
            offset = self.width * 0.3 if nearby else 0
            x = round((cloud * (self.width + 20) / count + offset - now * speed) % (self.width + 20)) - 20
            y = self.height // 2 - 1 + cloud * 3 if nearby else 4 + cloud * 7 % max(1, self.height // 2 - 3)
            canvas.sprite(x, y, CLOUD, 146 if nearby else 60)

    def cruise(self, now, phase):
        canvas = Canvas(self.width, self.height)
        self.draw_sky(canvas, now)
        self.draw_clouds(canvas, now)
        plane_width = max(map(len, PLANE))
        progress = smoothstep(0, 4, phase)
        x = round(-plane_width + (self.width // 2 + plane_width // 2) * progress)
        y = max(6, self.height // 3) + round(math.sin(now * 1.1) * 0.7)

        for trail in range(max(0, x - 24), max(0, x + 1)):
            canvas.put(trail, y + 3, "-" if (trail + int(now * 6)) % 3 else ".", 103)

        canvas.sprite(x, y, PLANE, 252)

        for column, char in enumerate(PLANE[3]):
            if char == "o":
                canvas.put(x + column, y + 3, char, 159)

        canvas.put(x + 2, y + 3, "*", 196 if math.sin(now * 5) > 0 else 88)
        self.draw_clouds(canvas, now, nearby=True)
        route_width = self.width - 22
        route_y = self.height - 4
        canvas.text(3, route_y, "o" + "-" * route_width + "o", 60)
        canvas.put(4 + round(min(1, phase / LANDING_START) * (route_width - 1)), route_y, ">", 223)
        canvas.text(self.width - 13, route_y, "ВОЛГОГРАД", 223)

        return canvas

    def landing(self, now, phase):
        canvas = Canvas(self.width, self.height)
        self.draw_sky(canvas, now)
        self.draw_clouds(canvas, now * 0.65)
        runway = self.height - 8
        terminal_left = self.width - 29
        terminal_top = runway - 7
        terminal_right = self.width - 3

        for y in range(terminal_top, runway - 1):
            beam = y in (terminal_top, runway - 2)

            for x in range(terminal_left, terminal_right + 1):
                edge = x in (terminal_left, terminal_right)
                char = "+" if beam and edge else "-" if beam else "|" if edge else " "
                canvas.put(x, y, char, 103)

        canvas.text(terminal_left + 8, terminal_top + 1, "ВОЛГОГРАД", 223)

        for x in range(terminal_left + 2, terminal_right - 1, 4):
            canvas.text(x, terminal_top + 3, "[#]", 222)

        tower_x = terminal_right - 4
        tower = (" _|_", "[###]", " '| '", "  |", "  |") if terminal_top >= 10 else (
            " _|_", "[###]", " '| '",
        )
        tower_y = terminal_top - len(tower)
        canvas.sprite(tower_x, tower_y, tower, 145)
        canvas.put(tower_x + 2, tower_y - 1, "*", 196 if math.sin(now * 4) > 0 else 88)

        for x in range(self.width):
            canvas.put(x, runway, "_", 145)
            canvas.put(x, runway + 2, "-" if (x + int(now * 8)) % 9 < 5 else " ", 103)

            if x % 6 == 2:
                canvas.put(x, runway - 1, ".", 220 if (x + int(now * 3)) % 4 else 137)

        descent = smoothstep(0, 4.8, phase)
        taxi = smoothstep(4.8, 7.5, phase)
        x = round(-14 + (self.width * 0.52 + 14) * descent + self.width * 0.16 * taxi)
        y = round(3 + (runway - 7) * descent)
        canvas.text(x + 2, runway + 1, ".......", 60)
        canvas.sprite(x, y, SMALL_PLANE, 252)
        canvas.put(x + 5, y + 1, "o", 159)

        return canvas

    def draw_buildings(self, canvas, now, bank):
        x = 1
        building = 0

        while x < self.width - 3:
            width = 4 + building % 4
            height = 3 + (building * 7) % max(1, min(5, bank - 5))
            top = bank - height

            if x + width < self.width * 0.12 or x > self.width * 0.46:
                for y in range(top, bank + 1):
                    for column in range(x, min(self.width, x + width)):
                        edge = column in (x, x + width - 1)
                        char = "_" if y == top else "|" if edge else " "
                        canvas.put(column, y, char, 60 if building % 2 else 103)

                        if not edge and y > top and (column - x) % 2 and (y - top) % 2:
                            lit = math.sin(building * 3 + column + int(now / 5) * 0.3) > -0.5
                            canvas.put(column, y, "#" if lit else ".", 222 if lit else 95)

            x += width + 1
            building += 1

    def draw_monument(self, canvas, bank):
        center = round(self.width * 0.27)
        hill_top = bank - 2
        sprite = MONUMENT if self.height >= 28 else SMALL_MONUMENT
        top = hill_top - len(sprite) + 1
        left = center - 9 if self.height >= 28 else center - 6

        for y in range(hill_top + 1, bank + 1):
            half = 4 + (y - hill_top) * 4
            canvas.text(center - half, y, "/" + "_" * (half * 2 - 1) + "\\", 28)

        canvas.sprite(left, top, sprite, 180)
        canvas.text(center - 4, hill_top + 1, "========", 137)
        canvas.text(center - 6, bank, "МАМАЕВ КУРГАН", 137)

    def draw_river(self, canvas, now, river_top):
        for y in range(river_top, self.height - 3):
            for x in range(self.width):
                wave = math.sin(x * 0.34 - now * 1.7 + y * 1.8)
                char = "~" if wave > 0.65 else "_" if wave < -0.3 else "." if x % 7 == 0 else " "
                shade = 37 if wave > 0.9 else 24 if y % 2 else 31

                if x > self.width * 0.55 and (x + y * 3) % 11 < 2 and wave > 0:
                    char, shade = "'", 178

                canvas.put(x, y, char, shade)

        canvas.text(3, river_top, "В О Л Г А", 180)
        bridge_left = round(self.width * 0.48)
        bridge_y = river_top + 1
        canvas.text(bridge_left, bridge_y, "_" * (self.width - bridge_left), 145)
        canvas.text(bridge_left, bridge_y + 1, "=" * (self.width - bridge_left), 103)

        for x in range(bridge_left + 3, self.width - 1, 10):
            canvas.put(x, bridge_y - 1, "+", 222)

            for y in range(bridge_y + 2, self.height - 3):
                canvas.put(x, y, "|", 60)

        boat_x = round(now * 2.2 % (self.width + 10)) - 10
        canvas.sprite(boat_x, river_top + 3, ("  _|_", " _|#|__", " \\_____/"), 223)

    def city(self, now):
        canvas = Canvas(self.width, self.height)
        self.draw_sky(canvas, now)
        river_top = self.height - 9
        bank = river_top - 1
        self.draw_buildings(canvas, now, bank)
        canvas.text(0, bank, "_" * self.width, 60)
        self.draw_monument(canvas, bank)
        self.draw_river(canvas, now, river_top)
        plane_x = self.width // 2 + round(math.sin(now * 0.2) * (self.width // 2 - 25) / 2)
        canvas.text(plane_x, 4, "--o-(_)-o--", 103)

        return canvas

    def frame(self, now, loop=False):
        if self.width < 52 or self.height < 22:
            canvas = Canvas(self.width, self.height)
            canvas.center(self.height // 2, "Нужно окно хотя бы 52 x 22", 223)
            return canvas

        phase = now % LOOP_SECONDS if loop else now

        if loop and phase >= LOOP_SECONDS - 2:
            canvas = self.city(now)
            progress = smoothstep(LOOP_SECONDS - 2, LOOP_SECONDS, phase)
            canvas.wipe(self.cruise(now, 0), progress)
            title = "С Н О В А   В   П У Т Ь"
            caption = "Следующий рейс — на Волгоград"
        elif phase < LANDING_START:
            canvas = self.cruise(now, phase)
            title = "Р Е Й С   Н А   В О Л Г О Г Р А Д"
            caption = "Впереди — Волга и вечерние огни"
        elif phase < CITY_START:
            canvas = self.landing(now, phase - LANDING_START)

            if phase < LANDING_START + TRANSITION_SECONDS:
                previous = self.cruise(now, phase)
                previous.wipe(canvas, smoothstep(LANDING_START, LANDING_START + TRANSITION_SECONDS, phase))
                canvas = previous

            title = "П О С А Д К А   В   В О Л Г О Г Р А Д Е"
            caption = "Снижаемся. Огни полосы всё ближе..." if phase < 14 else "Прилетели. Добро пожаловать!"
        else:
            canvas = self.city(now)

            if phase < CITY_START + TRANSITION_SECONDS:
                previous = self.landing(now, phase - LANDING_START)
                previous.wipe(canvas, smoothstep(CITY_START, CITY_START + TRANSITION_SECONDS, phase), vertical=True)
                canvas = previous

            title = "В О Л Г О Г Р А Д"
            caption = "Добро пожаловать в Волгоград!"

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
    parser.add_argument("--preview", action="store_true", help="Напечатать панораму города")
    parser.add_argument("--loop", action="store_true", help="Повторять полёт, посадку и панораму города")
    args = parser.parse_args()

    if not 1 <= args.fps <= 60:
        parser.error("--fps должен быть от 1 до 60")

    if args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0):
        parser.error("--duration должен быть конечным положительным числом")

    size = shutil.get_terminal_size((90, 32))
    scene = FlightToVolgograd(max(1, size.columns - 1), max(1, size.lines - 1))
    interactive = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"

    if not args.preview and not interactive:
        print(
            "Показан один кадр: вывод не распознан как терминал.\n"
            "Для анимации откройте вкладку Terminal и выполните: python3 volgograd.py",
            file=sys.stderr,
        )

    if args.preview or not interactive:
        print(scene.frame(CITY_START + TRANSITION_SECONDS + 1).render(color=False))
        return

    color = not args.no_color and "NO_COLOR" not in os.environ
    start = time.monotonic()

    try:
        with terminal_screen(color):
            while True:
                now = time.monotonic()

                if args.duration is not None and now - start >= args.duration:
                    break

                size = shutil.get_terminal_size((90, 32))
                width, height = max(1, size.columns - 1), max(1, size.lines - 1)

                if (width, height) != (scene.width, scene.height):
                    scene = FlightToVolgograd(width, height)
                    sys.stdout.write(f"{ESC}2J")

                sys.stdout.write(f"{ESC}H{scene.frame(now - start, args.loop).render(color)}")
                sys.stdout.flush()
                time.sleep(max(0, 1 / args.fps - (time.monotonic() - now)))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
