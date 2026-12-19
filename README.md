
## Запуск

Нужен Python 3.10 или новее. Дополнительные библиотеки устанавливать не нужно.

```bash
git clone https://github.com/KrotovPetr/new-year-terminal.git
cd new-year-terminal
python3 new_year.py
```

Для отдельной анимации букета роз:

```bash
python3 roses.py --loop --fps 30
```

Самолёт до Волгограда и вечерняя панорама города:

```bash
python3 volgograd.py --loop --fps 30
```

Дорожка из Kinder и Bueno к большому подарку со сладостями:

```bash
python3 kinder.py --loop --fps 30
```

В Windows вместо `python3` используйте `py`.

Запускайте во вкладке **Terminal** редактора или в отдельном терминале.
Если вывод перехвачен панелью Run/Output, скрипт покажет один неподвижный кадр
и напечатает подсказку. Завершить анимацию можно нажатием **Ctrl+C**.


## Параметры

| Параметр | Действие |
| --- | --- |
| `--fps 30` | Частота кадров от 1 до 60; по умолчанию 20 |
| `--duration 30` | Завершить анимацию через 30 секунд |
| `--no-color` | Анимация без цветов |
| `--preview` | Напечатать один кадр |
| `--loop` (roses.py, volgograd.py, kinder.py) | Повторять сцену |
| `--help` | Показать справку |

```bash
python3 new_year.py --fps 30 --duration 60
```

