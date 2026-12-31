# CyberHUD Desktop Monitor
![CyberHUD Preview](preview.png)

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![PyQt6](https://img.shields.io/badge/PyQt6-6.12-green.svg)
![Windows](https://img.shields.io/badge/Windows-10%2B-lightgrey)

Лёгкий и стильный виджет системного мониторинга для рабочего стола Windows. Показывает в реальном времени загрузку CPU, RAM, диска, сетевой трафик, пинг и самые ресурсоёмкие процессы в компактном полупрозрачном окне с кибер-дизайном.

## 📸 Скриншот

![Скриншот виджета](preview.png)

## ✨ Особенности

- **Компактный дизайн**: Фиксированная ширина 320px, полупрозрачный тёмный фон с закруглёнными углами и неоновая рамка.
- **Безрамочное окно**: Перетаскивается мышью за любую область.
- **Управление через трей**: Иконка в системном трее для скрытия/показа и выхода.
- **Режим поверх всех окон**: Переключаемая опция "Always on Top".
- **Три цветовые темы**: Кибер-циан (#00F0FF), Матрица-зелёный (#00FF66), Янтарный (#F59E0B).
- **Обновление в реальном времени**:
  - CPU: процент загрузки, частота, количество ядер, прогресс-бар.
  - RAM: использовано/всего GB, процент, прогресс-бар.
  - DISK (C:): занято/свободно GB, процент, прогресс-бар.
  - NETWORK: скорость скачивания/отдачи (MB/s), пинг до 1.1.1.1 (в отдельном потоке).
  - TOP‑3 процесса: самые прожорливые программы с % CPU и RAM.

## 🚀 Быстрый старт

### Установка зависимостей

```bash
pip install -r requirements.txt
```

или вручную:

```bash
pip install PyQt6 psutil pyinstaller
```

### Запуск из исходников

```bash
python CyberHUD.py
```

### Сборка в исполняемый файл (EXE)

Запустите скрипт сборки:

```bash
build_exe.bat
```

Или вручную:

```bash
pyinstaller --onefile --windowed --icon=icon.ico --name CyberHUD CyberHUD.py
```

Готовый `CyberHUD.exe` появится в папке `dist`.

## 🛠 Использование

- **Перетаскивание**: Зажмите левую кнопку мыши в любой части окна и перемещайте.
- **Кнопки управления** (правый верхний угол):
  - `🔒` – переключает режим «Поверх всех окон».
  - `🎨` – циклически меняет цветовую тему.
  - `×` – скрывает окно в системный трей.
- **Системный трей**: Кликните по иконке в трее, чтобы показать/скрыть окно; правый клик открывает меню с выходом.

## 📦 Структура проекта

```
CyberHUD/
├── CyberHUD.py          # Основной скрипт
├── requirements.txt     # Зависимости Python
├── build_exe.bat        # Скрипт сборки EXE
├── README.md            # Этот файл
└── icon.ico            # Иконка приложения (опционально)
```

## 🔧 Технические детали

- **Язык**: Python 3.8+
- **GUI**: PyQt6
- **Системный мониторинг**: psutil
- **Пинг**: выполняется в отдельном потоке (`QThread`) чтобы не блокировать интерфейс.
- **Стили**: CSS‑подобные строки для виджетов Qt, кастомная отрисовка фона с закруглениями.

## 📦 Релизы

Готовые сборки доступны в разделе [Releases](https://github.com/konstantinpkaggl-png/CyberHUD/releases) репозитория. Скачайте `CyberHUD.exe` для использования без установки Python.

**Скачать последнюю версию:** [CyberHUD.exe](https://github.com/konstantinpkaggl-png/CyberHUD/releases/latest/download/CyberHUD.exe)

Первая версия v1.0.0 уже доступна для скачивания!

## 📄 Лицензия

MIT

---

# CyberHUD Desktop Monitor (English)
![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![PyQt6](https://img.shields.io/badge/PyQt6-6.12-green.svg)
![Windows](https://img.shields.io/badge/Windows-10%2B-lightgrey)

Lightweight and stylish system monitoring widget for Windows desktop. Displays real‑time CPU, RAM, disk, network traffic, ping and most resource‑hungry processes in a compact translucent window with cyber‑design.

## 📸 Screenshot

![Widget screenshot](preview.png)

## ✨ Features

- **Compact design**: Fixed width 320px, translucent dark background with rounded corners and neon border.
- **Frameless window**: Draggable by any area.
- **Tray management**: System tray icon for hide/show and exit.
- **Always‑on‑top mode**: Toggleable "Always on Top" option.
- **Three color themes**: Cyber‑cyan (#00F0FF), Matrix‑green (#00FF66), Amber (#F59E0B).
- **Real‑time updates**:
  - CPU: load percentage, frequency, core count, progress bar.
  - RAM: used/total GB, percentage, progress bar.
  - DISK (C:): used/free GB, percentage, progress bar.
  - NETWORK: download/upload speed (MB/s), ping to 1.1.1.1 (separate thread).
  - TOP‑3 processes: most resource‑hungry programs with % CPU and RAM.

## 🚀 Quick Start

### Install dependencies

```bash
pip install -r requirements.txt
```

or manually:

```bash
pip install PyQt6 psutil pyinstaller
```

### Run from source

```bash
python CyberHUD.py
```

### Build to standalone EXE

Run the build script:

```bash
build_exe.bat
```

Or manually:

```bash
pyinstaller --onefile --windowed --icon=icon.ico --name CyberHUD CyberHUD.py
```

The resulting `CyberHUD.exe` will appear in the `dist` folder.

## 🛠 Usage

- **Dragging**: Hold left mouse button anywhere on the window and move.
- **Control buttons** (top‑right corner):
  - `🔒` – toggles "Always on Top" mode.
  - `🎨` – cycles through color themes.
  - `×` – hides window to system tray.
- **System tray**: Click tray icon to show/hide; right‑click opens menu with exit option.

## 📦 Project Structure

```
CyberHUD/
├── CyberHUD.py          # Main script
├── requirements.txt     # Python dependencies
├── build_exe.bat        # EXE build script
├── README.md            # This file
└── icon.ico            # Application icon (optional)
```

## 🔧 Technical Details

- **Language**: Python 3.8+
- **GUI**: PyQt6
- **System monitoring**: psutil
- **Ping**: runs in a separate thread (`QThread`) to avoid UI freezing.
- **Styling**: CSS‑like strings for Qt widgets, custom background painting with rounded corners.

## 📦 Releases

Pre‑built releases are available in the [Releases](https://github.com/konstantinpkaggl-png/CyberHUD/releases) section. Download `CyberHUD.exe` to run without Python installation.

**Download latest version:** [CyberHUD.exe](https://github.com/konstantinpkaggl-png/CyberHUD/releases/latest/download/CyberHUD.exe)

First release v1.0.0 is now available for download!

## 📄 License

MIT