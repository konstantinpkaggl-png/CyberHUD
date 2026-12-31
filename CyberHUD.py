#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CyberHUD Desktop Monitor - Enhanced Version
Легкий виджет системного мониторинга для рабочего стола Windows.
"""

import sys
import os
import json
import time
import threading
import subprocess
import re
import socket
import atexit
import winreg
from datetime import datetime, timedelta
from pathlib import Path

import psutil
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal, QPoint, QSize, QSettings
from PyQt6.QtGui import (QPainter, QPen, QColor, QBrush, QFont, QFontDatabase, 
                         QIcon, QPainterPath, QImage, QPixmap)
from PyQt6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QProgressBar,
                             QVBoxLayout, QHBoxLayout, QSystemTrayIcon, QMenu, QSpacerItem,
                             QSizePolicy, QGraphicsDropShadowEffect, QSizeGrip, QMessageBox)
from PyQt6.QtNetwork import QLocalServer


# ==================== КОНФИГУРАЦИЯ И УТИЛИТЫ ====================
class ConfigManager:
    """Управление настройками приложения"""
    
    CONFIG_FILE = "config.json"
    DEFAULT_CONFIG = {
        "window_position": {"x": 100, "y": 100},
        "window_size": {"width": 320, "height": 480},
        "theme": "cyber",
        "background_opacity": 0.0,  # 0% по умолчанию (полная прозрачность)
        "always_on_top": True,
        "autostart": False
    }
    
    @classmethod
    def load(cls):
        """Загружает конфигурацию из файла"""
        config_path = Path(cls.CONFIG_FILE)
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    # Объединяем с дефолтными значениями
                    config = cls.DEFAULT_CONFIG.copy()
                    config.update(loaded)
                    return config
            except Exception as e:
                print(f"Ошибка загрузки конфигурации: {e}")
        return cls.DEFAULT_CONFIG.copy()
    
    @classmethod
    def save(cls, config):
        """Сохраняет конфигурацию в файл"""
        try:
            with open(cls.CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Ошибка сохранения конфигурации: {e}")
            return False
    
    @classmethod
    def set_autostart(cls, enable=True):
        """Устанавливает или удаляет автозапуск в реестре Windows"""
        try:
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS) as key:
                app_name = "CyberHUD"
                if enable:
                    # Полный путь к исполняемому файлу
                    exe_path = os.path.abspath(sys.argv[0])
                    if not exe_path.endswith('.exe'):
                        # Если запущен как скрипт, предполагаем что EXE будет рядом
                        exe_path = os.path.join(os.path.dirname(exe_path), "CyberHUD.exe")
                    winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, f'"{exe_path}"')
                    print(f"Автозапуск добавлен: {exe_path}")
                else:
                    try:
                        winreg.DeleteValue(key, app_name)
                        print("Автозапуск удален")
                    except FileNotFoundError:
                        pass  # Ключ не существует
            return True
        except Exception as e:
            print(f"Ошибка работы с реестром: {e}")
            return False
    
    @classmethod
    def get_autostart_status(cls):
        """Проверяет, включен ли автозапуск"""
        try:
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ) as key:
                try:
                    value, _ = winreg.QueryValueEx(key, "CyberHUD")
                    return True
                except FileNotFoundError:
                    return False
        except Exception:
            return False


# ==================== КЛАСС ПОТОКА ДЛЯ ПИНГА (исправленный) ====================
class PingThread(QThread):
    """Отдельный поток для измерения пинга до 1.1.1.1 через socket"""
    ping_result = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.running = True
        self.socket_timeout = 2  # секунды
    
    def ping_host(self, host="1.1.1.1", port=443):
        """Измеряет пинг через TCP соединение"""
        try:
            start_time = time.time()
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.socket_timeout)
            sock.connect((host, port))
            sock.close()
            elapsed_ms = (time.time() - start_time) * 1000
            return int(elapsed_ms)
        except socket.timeout:
            return None
        except Exception:
            return None
    
    def run(self):
        while self.running:
            try:
                ping_ms = self.ping_host()
                if ping_ms is not None:
                    self.ping_result.emit(f"{ping_ms} ms")
                else:
                    self.ping_result.emit("---")
            except Exception:
                self.ping_result.emit("---")
            time.sleep(2)  # Пинг каждые 2 секунды
    
    def stop(self):
        self.running = False


# ==================== ГЛАВНОЕ ОКНО ====================
class CyberHUD(QWidget):
    def __init__(self):
        super().__init__()
        
        # Загрузка конфигурации
        self.config = ConfigManager.load()
        
        # Проверка на повторный запуск
        self.local_server = QLocalServer()
        server_name = "cyberhud_single_instance"
        if self.local_server.listen(server_name):
            # Первый экземпляр
            self.local_server.newConnection.connect(self.on_new_connection)
        else:
            # Уже запущен другой экземпляр
            QMessageBox.warning(None, "CyberHUD", 
                               "CyberHUD уже запущен!\nИспользуйте иконку в системном трее.")
            sys.exit(1)
        
        # Настройка окна
        self.setWindowTitle("CyberHUD Desktop Monitor")
        
        # Размер и позиция из конфига
        width = self.config["window_size"]["width"]
        height = self.config["window_size"]["height"]
        self.setMinimumSize(200, 300)
        self.resize(width, height)
        
        pos = self.config["window_position"]
        self.move(pos["x"], pos["y"])
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Настройки прозрачности
        self.background_opacity = self.config["background_opacity"]  # 0.0 - 1.0
        
        # Переменные для перетаскивания окна
        self.drag_pos = None
        self.is_resizing = False
        self.resize_start_pos = None
        self.resize_start_size = None
        
        # Цвета темы
        self.theme_colors = {
            "cyber": "#00F0FF",
            "matrix": "#00FF66",
            "amber": "#F59E0B"
        }
        self.current_theme = self.config["theme"]
        self.accent_color = self.theme_colors[self.current_theme]
        
        # Данные сети для вычисления скорости
        self.last_net_io = psutil.net_io_counters()
        self.last_time = time.time()
        
        # Кеширование предыдущих значений для предотвращения лишних перерисовок
        self.last_cpu_percent = 0.0
        self.last_ram_percent = 0.0
        self.last_disk_percent = 0.0
        self.last_net_down = 0.0
        self.last_net_up = 0.0
        self.last_top_processes = ["", "", ""]
        
        # Инициализация UI
        self.init_ui()
        self.init_tray()
        
        # Настройка поверх всех окон
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, self.config["always_on_top"])
        
        # Быстрый таймер обновления CPU/RAM/DISK/NETWORK (1.5 секунды)
        self.fast_timer = QTimer()
        self.fast_timer.timeout.connect(self.update_fast_stats)
        self.fast_timer.start(1500)
        
        # Медленный таймер обновления топ-процессов (5 секунд)
        self.slow_timer = QTimer()
        self.slow_timer.timeout.connect(self.update_top_processes)
        self.slow_timer.start(5000)
        
        # Поток для пинга
        self.ping_thread = PingThread()
        self.ping_thread.ping_result.connect(self.update_ping)
        self.ping_thread.start()
        
        # Применяем стили
        self.apply_styles()
        
        # Сохраняем конфигурацию при закрытии
        atexit.register(self.save_config)
    
    def on_new_connection(self):
        """Обработка попытки запуска второго экземпляра"""
        # Можно показать окно или игнорировать
        self.show()
        self.raise_()
        self.activateWindow()
    
    def init_ui(self):
        # Главный вертикальный лейаут
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)
        
        # ===== Заголовок с кнопками управления =====
        header_layout = QHBoxLayout()
        
        # Левый блок: заголовок и время
        self.title_label = QLabel("CYBERHUD // SYS MONITOR")
        self.time_label = QLabel("00:00:00")
        self.uptime_label = QLabel("Uptime: --")
        
        left_header = QVBoxLayout()
        left_header.addWidget(self.title_label)
        left_header.addWidget(self.time_label)
        left_header.addWidget(self.uptime_label)
        
        # Правый блок: кнопки управления
        button_layout = QHBoxLayout()
        
        # Кнопка прозрачности фона
        self.opacity_btn = QPushButton("☁")
        self.opacity_btn.setFixedSize(24, 24)
        self.opacity_btn.setCheckable(True)
        self.opacity_btn.setChecked(self.background_opacity > 0)
        self.opacity_btn.clicked.connect(self.toggle_background_opacity)
        self.opacity_btn.setToolTip("Прозрачность фона")
        
        # Кнопка поверх всех окон
        self.topmost_btn = QPushButton("🔒")
        self.topmost_btn.setFixedSize(24, 24)
        self.topmost_btn.setCheckable(True)
        self.topmost_btn.setChecked(self.config["always_on_top"])
        self.topmost_btn.clicked.connect(self.toggle_topmost)
        self.topmost_btn.setToolTip("Поверх всех окон")
        
        # Кнопка смены темы
        self.theme_btn = QPushButton("🎨")
        self.theme_btn.setFixedSize(24, 24)
        self.theme_btn.clicked.connect(self.switch_theme)
        self.theme_btn.setToolTip("Сменить тему")
        
        # Кнопка закрытия
        self.close_btn = QPushButton("×")
        self.close_btn.setFixedSize(24, 24)
        self.close_btn.clicked.connect(self.hide_window)
        self.close_btn.setToolTip("Скрыть в трей")
        
        button_layout.addWidget(self.opacity_btn)
        button_layout.addWidget(self.topmost_btn)
        button_layout.addWidget(self.theme_btn)
        button_layout.addWidget(self.close_btn)
        button_layout.setSpacing(4)
        
        header_layout.addLayout(left_header)
        header_layout.addStretch()
        header_layout.addLayout(button_layout)
        main_layout.addLayout(header_layout)
        
        # Горизонтальный разделитель
        separator = QLabel()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: rgba(255, 255, 255, 0.1);")
        main_layout.addWidget(separator)
        
        # ===== CPU =====
        cpu_group = self.create_stat_group("CPU", "percent", "freq", "cores")
        self.cpu_percent_label = QLabel("--%")
        self.cpu_freq_label = QLabel("-- GHz")
        self.cpu_cores_label = QLabel("-- cores")
        self.cpu_bar = QProgressBar()
        self.cpu_bar.setFixedHeight(8)
        self.cpu_bar.setTextVisible(False)
        cpu_group["layout"].addWidget(self.cpu_percent_label)
        cpu_group["layout"].addWidget(self.cpu_freq_label)
        cpu_group["layout"].addWidget(self.cpu_cores_label)
        cpu_group["layout"].addWidget(self.cpu_bar)
        main_layout.addWidget(cpu_group["widget"])
        
        # ===== RAM =====
        ram_group = self.create_stat_group("RAM", "used", "total", "percent")
        self.ram_used_label = QLabel("-- GB")
        self.ram_total_label = QLabel("-- GB")
        self.ram_percent_label = QLabel("--%")
        self.ram_bar = QProgressBar()
        self.ram_bar.setFixedHeight(8)
        self.ram_bar.setTextVisible(False)
        ram_group["layout"].addWidget(self.ram_used_label)
        ram_group["layout"].addWidget(self.ram_total_label)
        ram_group["layout"].addWidget(self.cpu_percent_label)
        ram_group["layout"].addWidget(self.ram_bar)
        main_layout.addWidget(ram_group["widget"])
        
        # ===== DISK (C:) =====
        disk_group = self.create_stat_group("DISK (C:)", "used", "free", "percent")
        self.disk_used_label = QLabel("-- GB")
        self.disk_free_label = QLabel("-- GB")
        self.disk_percent_label = QLabel("--%")
        self.disk_bar = QProgressBar()
        self.disk_bar.setFixedHeight(8)
        self.disk_bar.setTextVisible(False)
        disk_group["layout"].addWidget(self.disk_used_label)
        disk_group["layout"].addWidget(self.disk_free_label)
        disk_group["layout"].addWidget(self.disk_percent_label)
        disk_group["layout"].addWidget(self.disk_bar)
        main_layout.addWidget(disk_group["widget"])
        
        # ===== NETWORK =====
        net_group = self.create_stat_group("NETWORK", "down", "up", "ping")
        self.net_down_label = QLabel("↓ -- MB/s")
        self.net_up_label = QLabel("↑ -- MB/s")
        self.ping_label = QLabel("ping: --")
        net_group["layout"].addWidget(self.net_down_label)
        net_group["layout"].addWidget(self.net_up_label)
        net_group["layout"].addWidget(self.ping_label)
        main_layout.addWidget(net_group["widget"])
        
        # ===== TOP PROCESSES =====
        top_group = self.create_stat_group("TOP PROCESSES", "name", "cpu", "ram")
        self.top1_label = QLabel("1. --")
        self.top2_label = QLabel("2. --")
        self.top3_label = QLabel("3. --")
        top_group["layout"].addWidget(self.top1_label)
        top_group["layout"].addWidget(self.top2_label)
        top_group["layout"].addWidget(self.top3_label)
        main_layout.addWidget(top_group["widget"])
        
        # Нижний отступ
        main_layout.addStretch()
        
        # Добавляем QSizeGrip для изменения размера
        self.size_grip = QSizeGrip(self)
        self.size_grip.setFixedSize(16, 16)
        
        self.setLayout(main_layout)
    
    def create_stat_group(self, title, *subtitle_keys):
        """Создает группу с заголовком и горизонтальным лейаутом для показателей"""
        widget = QWidget()
        widget.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        
        # Заголовок группы
        title_label = QLabel(title)
        title_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(title_label)
        
        # Контейнер для показателей
        metrics_layout = QHBoxLayout()
        metrics_layout.setSpacing(10)
        layout.addLayout(metrics_layout)
        
        widget.setLayout(layout)
        return {"widget": widget, "layout": metrics_layout}
    
    def apply_styles(self):
        """Применяет стили к виджетам"""
        accent = self.accent_color
        
        # Стиль заголовка
        title_style = """
        font-weight: bold; 
        font-size: 14px; 
        font-family: 'Segoe UI', 'Arial', sans-serif;
        color: white;
        """
        self.title_label.setStyleSheet(title_style)
        
        # Стиль времени и аптайма
        time_style = """
        font-size: 12px; 
        font-family: 'Consolas', 'Courier New', monospace;
        color: rgba(255, 255, 255, 0.9);
        """
        self.time_label.setStyleSheet(time_style)
        self.uptime_label.setStyleSheet(time_style)
        
        # Эффекты тени для читаемости
        shadow_effect = QGraphicsDropShadowEffect()
        shadow_effect.setBlurRadius(3)
        shadow_effect.setColor(QColor(0, 0, 0, 180))
        shadow_effect.setOffset(1, 1)
        
        # Применяем тень к важным текстовым элементам
        for label in [self.title_label, self.time_label, self.uptime_label,
                     self.cpu_percent_label, self.cpu_freq_label, self.cpu_cores_label,
                     self.ram_used_label, self.ram_total_label, self.ram_percent_label,
                     self.disk_used_label, self.disk_free_label, self.disk_percent_label,
                     self.net_down_label, self.net_up_label, self.ping_label,
                     self.top1_label, self.top2_label, self.top3_label]:
            label.setGraphicsEffect(shadow_effect)
        
        # Стиль для прогресс-баров с тенью
        bar_style = f"""
        QProgressBar {{
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 4px;
            background-color: rgba(255, 255, 255, 0.05);
        }}
        QProgressBar::chunk {{
            border-radius: 4px;
            background-color: {accent};
        }}
        """
        self.cpu_bar.setStyleSheet(bar_style)
        self.ram_bar.setStyleSheet(bar_style)
        self.disk_bar.setStyleSheet(bar_style)
        
        # Тень для прогресс-баров
        bar_shadow = QGraphicsDropShadowEffect()
        bar_shadow.setBlurRadius(5)
        bar_shadow.setColor(QColor(0, 0, 0, 120))
        bar_shadow.setOffset(1, 1)
        self.cpu_bar.setGraphicsEffect(bar_shadow)
        self.ram_bar.setGraphicsEffect(bar_shadow)
        self.disk_bar.setGraphicsEffect(bar_shadow)
        
        # Стиль кнопок
        button_style = f"""
        QPushButton {{
            background-color: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 4px;
            color: white;
            font-weight: bold;
            font-size: 11px;
        }}
        QPushButton:hover {{
            background-color: rgba(255, 255, 255, 0.15);
            border-color: {accent};
        }}
        QPushButton:pressed {{
            background-color: {accent};
            color: black;
        }}
        QPushButton:checked {{
            background-color: {accent};
            color: black;
        }}
        """
        self.opacity_btn.setStyleSheet(button_style)
        self.topmost_btn.setStyleSheet(button_style)
        self.theme_btn.setStyleSheet(button_style)
        self.close_btn.setStyleSheet(button_style)
        
        # Тень для кнопок
        btn_shadow = QGraphicsDropShadowEffect()
        btn_shadow.setBlurRadius(3)
        btn_shadow.setColor(QColor(0, 0, 0, 150))
        btn_shadow.setOffset(1, 1)
        self.opacity_btn.setGraphicsEffect(btn_shadow)
        self.topmost_btn.setGraphicsEffect(btn_shadow)
        self.theme_btn.setGraphicsEffect(btn_shadow)
        self.close_btn.setGraphicsEffect(btn_shadow)
        
        # Стиль для меток данных
        data_style = """
        font-size: 12px; 
        font-family: 'Consolas', 'Courier New', monospace;
        color: white;
        """
        for label in [self.cpu_percent_label, self.cpu_freq_label, self.cpu_cores_label,
                     self.ram_used_label, self.ram_total_label, self.ram_percent_label,
                     self.disk_used_label, self.disk_free_label, self.disk_percent_label,
                     self.net_down_label, self.net_up_label, self.ping_label,
                     self.top1_label, self.top2_label, self.top3_label]:
            label.setStyleSheet(data_style)
        
        # Стиль для заголовков групп
        group_title_style = f"""
        font-weight: bold; 
        font-size: 13px; 
        color: {accent};
        font-family: 'Segoe UI', 'Arial', sans-serif;
        """
        # Применяем ко всем заголовкам групп
        for child in self.findChildren(QLabel):
            if child.text() in ["CPU", "RAM", "DISK (C:)", "NETWORK", "TOP PROCESSES"]:
                child.setStyleSheet(group_title_style)
                # Тень для заголовков групп
                group_shadow = QGraphicsDropShadowEffect()
                group_shadow.setBlurRadius(3)
                group_shadow.setColor(QColor(0, 0, 0, 180))
                group_shadow.setOffset(1, 1)
                child.setGraphicsEffect(group_shadow)
    
    def init_tray(self):
        """Инициализирует иконку в системном трее"""
        self.tray_icon = QSystemTrayIcon(self)
        
        # Загружаем иконку для трея
        tray_icon_path = "icons/cyberhud_tray_32.png"
        if os.path.exists(tray_icon_path):
            self.tray_icon.setIcon(QIcon(tray_icon_path))
        else:
            # Используем стандартную иконку
            self.tray_icon.setIcon(QIcon.fromTheme("system-monitor"))
        
        tray_menu = QMenu()
        
        # Основные действия
        show_action = tray_menu.addAction("Показать CyberHUD")
        show_action.triggered.connect(self.show_window)
        
        hide_action = tray_menu.addAction("Скрыть")
        hide_action.triggered.connect(self.hide_window)
        
        tray_menu.addSeparator()
        
        # Автозапуск
        autostart_action = tray_menu.addAction("Автозапуск с Windows")
        autostart_action.setCheckable(True)
        autostart_action.setChecked(ConfigManager.get_autostart_status())
        autostart_action.triggered.connect(self.toggle_autostart)
        
        tray_menu.addSeparator()
        
        # Настройки темы
        theme_menu = tray_menu.addMenu("Тема")
        cyber_action = theme_menu.addAction("Кибер-циан")
        cyber_action.triggered.connect(lambda: self.set_theme("cyber"))
        
        matrix_action = theme_menu.addAction("Матрица-зелёный")
        matrix_action.triggered.connect(lambda: self.set_theme("matrix"))
        
        amber_action = theme_menu.addAction("Янтарный")
        amber_action.triggered.connect(lambda: self.set_theme("amber"))
        
        # Прозрачность фона
        opacity_menu = tray_menu.addMenu("Прозрачность фона")
        
        opacity_0_action = opacity_menu.addAction("0% (полная прозрачность)")
        opacity_0_action.triggered.connect(lambda: self.set_background_opacity(0.0))
        
        opacity_40_action = opacity_menu.addAction("40% (полупрозрачный)")
        opacity_40_action.triggered.connect(lambda: self.set_background_opacity(0.4))
        
        opacity_80_action = opacity_menu.addAction("80% (почти непрозрачный)")
        opacity_80_action.triggered.connect(lambda: self.set_background_opacity(0.8))
        
        tray_menu.addSeparator()
        
        # Выход
        quit_action = tray_menu.addAction("Выход")
        quit_action.triggered.connect(self.quit_app)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        self.tray_icon.activated.connect(self.tray_activated)
    
    def tray_activated(self, reason):
        """Обработка клика по иконке в трее"""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible():
                self.hide_window()
            else:
                self.show_window()
    
    def show_window(self):
        """Показывает окно"""
        self.show()
        self.raise_()
        self.activateWindow()
    
    def toggle_background_opacity(self):
        """Переключает прозрачность фона"""
        opacity_levels = [0.0, 0.4, 0.8]
        current_idx = 0
        for i, level in enumerate(opacity_levels):
            if abs(self.background_opacity - level) < 0.1:
                current_idx = i
                break
        
        next_idx = (current_idx + 1) % len(opacity_levels)
        self.set_background_opacity(opacity_levels[next_idx])
    
    def set_background_opacity(self, opacity):
        """Устанавливает уровень прозрачности фона"""
        self.background_opacity = opacity
        self.opacity_btn.setChecked(opacity > 0)
        
        # Обновляем иконку кнопки
        if opacity == 0.0:
            self.opacity_btn.setText("☁")
            self.opacity_btn.setToolTip("Фон: 0% (полная прозрачность)")
        elif opacity == 0.4:
            self.opacity_btn.setText("☁")
            self.opacity_btn.setToolTip("Фон: 40% (полупрозрачный)")
        else:
            self.opacity_btn.setText("☁")
            self.opacity_btn.setToolTip("Фон: 80% (почти непрозрачный)")
        
        self.update()  # Перерисовываем окно
    
    def toggle_topmost(self):
        """Переключает режим 'Поверх всех окон'"""
        on_top = self.topmost_btn.isChecked()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on_top)
        self.show_window()
        self.topmost_btn.setText("🔒" if on_top else "📄")
        self.topmost_btn.setToolTip("Поверх всех окон" if on_top else "На рабочем столе")
        self.config["always_on_top"] = on_top
    
    def switch_theme(self):
        """Циклически переключает цветовую тему"""
        themes = list(self.theme_colors.keys())
        idx = themes.index(self.current_theme)
        self.current_theme = themes[(idx + 1) % len(themes)]
        self.accent_color = self.theme_colors[self.current_theme]
        self.config["theme"] = self.current_theme
        self.apply_styles()
    
    def set_theme(self, theme_name):
        """Устанавливает конкретную тему"""
        if theme_name in self.theme_colors:
            self.current_theme = theme_name
            self.accent_color = self.theme_colors[theme_name]
            self.config["theme"] = theme_name
            self.apply_styles()
    
    def toggle_autostart(self):
        """Переключает автозапуск с Windows"""
        enabled = ConfigManager.get_autostart_status()
        success = ConfigManager.set_autostart(not enabled)
        if success:
            self.config["autostart"] = not enabled
    
    def hide_window(self):
        """Скрывает окно в трей"""
        self.hide()
    
    def quit_app(self):
        """Завершает приложение"""
        self.save_config()
        self.fast_timer.stop()
        self.slow_timer.stop()
        self.ping_thread.stop()
        self.ping_thread.wait()
        self.tray_icon.hide()
        QApplication.quit()
    
    def save_config(self):
        """Сохраняет текущую конфигурацию"""
        self.config["window_position"] = {"x": self.x(), "y": self.y()}
        self.config["window_size"] = {"width": self.width(), "height": self.height()}
        self.config["background_opacity"] = self.background_opacity
        ConfigManager.save(self.config)
    
    def update_fast_stats(self):
        """Обновляет CPU, RAM, диск, сеть и время с проверкой изменений"""
        changed = False
        
        try:
            # Время (всегда обновляем)
            now = datetime.now()
            self.time_label.setText(now.strftime("%H:%M:%S"))
            # Аптайм
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            uptime = now - boot_time
            uptime_str = str(uptime).split('.')[0]
            self.uptime_label.setText(f"Uptime: {uptime_str}")
        except Exception as e:
            print(f"Ошибка обновления времени: {e}")
        
        try:
            # CPU
            cpu_percent = psutil.cpu_percent(interval=0.05)  # меньше блокировка
            cpu_freq = psutil.cpu_freq()
            
            # Делим частоту на 1000 для отображения в GHz
            if cpu_freq:
                cpu_freq_ghz = cpu_freq.current / 1000
                cpu_freq_str = f"{cpu_freq_ghz:.2f}"
            else:
                cpu_freq_str = "--"
            
            # Проверяем изменение CPU процента >0.5%
            if abs(cpu_percent - self.last_cpu_percent) > 0.5:
                self.cpu_percent_label.setText(f"{cpu_percent:.1f}%")
                self.cpu_bar.setValue(int(cpu_percent))
                self.last_cpu_percent = cpu_percent
                changed = True
            else:
                # Обновляем текст всё равно, но без вызова update()
                self.cpu_percent_label.setText(f"{cpu_percent:.1f}%")
                self.cpu_bar.setValue(int(cpu_percent))
            
            # Частота и ядра обновляем всегда (редко меняются)
            self.cpu_freq_label.setText(f"{cpu_freq_str} GHz")
            self.cpu_cores_label.setText(f"{psutil.cpu_count(logical=False)} cores")
        except Exception as e:
            print(f"Ошибка обновления CPU: {e}")
            self.cpu_percent_label.setText("--%")
            self.cpu_freq_label.setText("-- GHz")
            self.cpu_cores_label.setText("-- cores")
            self.cpu_bar.setValue(0)
            changed = True
        
        try:
            # RAM
            mem = psutil.virtual_memory()
            used_gb = mem.used / (1024**3)
            total_gb = mem.total / (1024**3)
            
            # Проверяем изменение процента RAM >0.5%
            if abs(mem.percent - self.last_ram_percent) > 0.5:
                self.ram_used_label.setText(f"{used_gb:.1f} GB")
                self.ram_total_label.setText(f"{total_gb:.1f} GB")
                self.ram_percent_label.setText(f"{mem.percent:.1f}%")
                self.ram_bar.setValue(int(mem.percent))
                self.last_ram_percent = mem.percent
                changed = True
            else:
                # Только текст без перерисовки
                self.ram_used_label.setText(f"{used_gb:.1f} GB")
                self.ram_total_label.setText(f"{total_gb:.1f} GB")
                self.ram_percent_label.setText(f"{mem.percent:.1f}%")
                self.ram_bar.setValue(int(mem.percent))
        except Exception as e:
            print(f"Ошибка обновления RAM: {e}")
            self.ram_used_label.setText("-- GB")
            self.ram_total_label.setText("-- GB")
            self.ram_percent_label.setText("--%")
            self.ram_bar.setValue(0)
            changed = True
        
        try:
            # DISK (C:)
            disk = psutil.disk_usage("C:\\")
            used_disk = disk.used / (1024**3)
            free_disk = disk.free / (1024**3)
            
            if abs(disk.percent - self.last_disk_percent) > 0.5:
                self.disk_used_label.setText(f"{used_disk:.1f} GB")
                self.disk_free_label.setText(f"{free_disk:.1f} GB")
                self.disk_percent_label.setText(f"{disk.percent:.1f}%")
                self.disk_bar.setValue(int(disk.percent))
                self.last_disk_percent = disk.percent
                changed = True
            else:
                self.disk_used_label.setText(f"{used_disk:.1f} GB")
                self.disk_free_label.setText(f"{free_disk:.1f} GB")
                self.disk_percent_label.setText(f"{disk.percent:.1f}%")
                self.disk_bar.setValue(int(disk.percent))
        except:
            self.disk_used_label.setText("--")
            self.disk_free_label.setText("--")
            self.disk_percent_label.setText("--%")
            self.disk_bar.setValue(0)
            changed = True
        
        try:
            # NETWORK скорость
            net_io = psutil.net_io_counters()
            now_time = time.time()
            dt = now_time - self.last_time
            if dt > 0:
                down_mb = (net_io.bytes_recv - self.last_net_io.bytes_recv) / (1024**2) / dt
                up_mb = (net_io.bytes_sent - self.last_net_io.bytes_sent) / (1024**2) / dt
                
                # Проверяем изменение скорости >0.01 MB/s
                if abs(down_mb - self.last_net_down) > 0.01 or abs(up_mb - self.last_net_up) > 0.01:
                    self.net_down_label.setText(f"↓ {down_mb:.2f} MB/s")
                    self.net_up_label.setText(f"↑ {up_mb:.2f} MB/s")
                    self.last_net_down = down_mb
                    self.last_net_up = up_mb
                    changed = True
                else:
                    self.net_down_label.setText(f"↓ {down_mb:.2f} MB/s")
                    self.net_up_label.setText(f"↑ {up_mb:.2f} MB/s")
                
                self.last_net_io = net_io
                self.last_time = now_time
        except Exception as e:
            print(f"Ошибка обновления сети: {e}")
            self.net_down_label.setText("↓ -- MB/s")
            self.net_up_label.setText("↑ -- MB/s")
            changed = True
        
        # Если были существенные изменения, вызываем перерисовку окна
        if changed:
            self.update()
    
    def update_top_processes(self):
        """Обновляет список топ-процессов (вызывается раз в 5 секунд)"""
        try:
            procs = []
            for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    cpu = p.info['cpu_percent']
                    mem = p.info['memory_percent']
                    name = p.info['name'] or "Unknown"
                    
                    # Пропускаем System Idle Process и другие системные процессы
                    if name.lower() in ['system idle process', 'system', 'idle']:
                        continue
                    
                    if cpu is not None and mem is not None:
                        procs.append((name, cpu, mem))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            # Сортируем по использованию CPU, потом RAM
            procs.sort(key=lambda x: (x[1], x[2]), reverse=True)
            top3 = procs[:3]
            
            labels = [self.top1_label, self.top2_label, self.top3_label]
            current_texts = [labels[i].text() for i in range(3)]
            
            for i, (name, cpu, mem) in enumerate(top3):
                # Обрезаем имя процесса если слишком длинное
                display_name = name[:15] + "..." if len(name) > 15 else name
                new_text = f"{i+1}. {display_name} (CPU:{cpu:.1f}%, RAM:{mem:.1f}%)"
                if new_text != current_texts[i]:
                    labels[i].setText(new_text)
            
            for i in range(len(top3), 3):
                if labels[i].text() != f"{i+1}. --":
                    labels[i].setText(f"{i+1}. --")
        except Exception as e:
            print(f"Ошибка обновления процессов: {e}")
            self.top1_label.setText("1. --")
            self.top2_label.setText("2. --")
            self.top3_label.setText("3. --")
    
    def update_ping(self, ping_str):
        """Обновляет значение пинга из отдельного потока"""
        self.ping_label.setText(f"ping: {ping_str}")
    
    # ===== СОБЫТИЯ МЫШИ ДЛЯ ПЕРЕТАСКИВАНИЯ И ИЗМЕНЕНИЯ РАЗМЕРА =====
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # Проверяем, находится ли курсор в области изменения размера
            if (self.width() - event.position().x() < 20 and 
                self.height() - event.position().y() < 20):
                self.is_resizing = True
                self.resize_start_pos = event.globalPosition().toPoint()
                self.resize_start_size = self.size()
            else:
                self.drag_pos = event.globalPosition().toPoint()
    
    def mouseMoveEvent(self, event):
        if self.is_resizing and self.resize_start_pos and self.resize_start_size:
            delta = event.globalPosition().toPoint() - self.resize_start_pos
            new_width = max(self.minimumWidth(), self.resize_start_size.width() + delta.x())
            new_height = max(self.minimumHeight(), self.resize_start_size.height() + delta.y())
            self.resize(new_width, new_height)
        elif self.drag_pos:
            delta = event.globalPosition().toPoint() - self.drag_pos
            self.move(self.pos() + delta)
            self.drag_pos = event.globalPosition().toPoint()
    
    def mouseReleaseEvent(self, event):
        self.drag_pos = None
        self.is_resizing = False
        self.resize_start_pos = None
        self.resize_start_size = None
    
    def resizeEvent(self, event):
        """Обработка изменения размера окна"""
        super().resizeEvent(event)
        # Обновляем позицию size grip
        self.size_grip.move(self.width() - self.size_grip.width(), 
                           self.height() - self.size_grip.height())
    
    # ===== КАСТОМНАЯ ОТРИСОВКА ФОНА =====
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Рисуем фон только если прозрачность больше 0
        if self.background_opacity > 0:
            # Полупрозрачный тёмный фон с закруглёнными углами
            path = QPainterPath()
            path.addRoundedRect(0, 0, self.width(), self.height(), 14, 14)
            
            # Фон с регулируемой прозрачностью
            bg_color = QColor(15, 18, 25, int(225 * self.background_opacity))
            painter.fillPath(path, bg_color)
            
            # Тонкая неоновая рамка
            pen = QPen(QColor(0, 240, 255, int(90 * self.background_opacity)), 1)
            painter.setPen(pen)
            painter.drawPath(path)


# ==================== ТОЧКА ВХОДА ====================
if __name__ == "__main__":
    import traceback
    import ctypes
    
    # Строгая защита от запуска дублей через именованный мьютекс Windows
    # Создаём мьютекс с глобальным именем (префикс "Global\\" для видимости во всех сессиях)
    mutex_name = "Global\\CyberHUD_SingleInstance_Mutex"
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, mutex_name)
    last_error = ctypes.windll.kernel32.GetLastError()
    
    # Если мьютекс уже существует (ERROR_ALREADY_EXISTS = 183), значит программа уже запущена
    if last_error == 183:
        print("CyberHUD уже запущен! Завершение нового процесса.")
        sys.exit(0)
    
    sys.excepthook = lambda exc_type, exc_value, exc_traceback: (
        print("".join(traceback.format_exception(exc_type, exc_value, exc_traceback))),
        sys.exit(1)
    )
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("CyberHUD Desktop Monitor")
    
    # Загружаем иконку приложения
    if os.path.exists("icon.ico"):
        app.setWindowIcon(QIcon("icon.ico"))
    
    window = CyberHUD()
    window.show()
    
    sys.exit(app.exec())