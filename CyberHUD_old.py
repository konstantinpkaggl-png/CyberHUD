#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CyberHUD Desktop Monitor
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
from datetime import datetime, timedelta

import psutil
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal, QPoint, QSize, QLocalServer, QSettings
from PyQt6.QtGui import QPainter, QPen, QColor, QBrush, QFont, QFontDatabase, QIcon, QPainterPath, QImage
from PyQt6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QProgressBar,
                             QVBoxLayout, QHBoxLayout, QSystemTrayIcon, QMenu, QSpacerItem,
                             QSizePolicy, QGraphicsDropShadowEffect, QSizeGrip)


# ==================== КЛАСС ПОТОКА ДЛЯ ПИНГА ====================

class PingThread(QThread):
    """Отдельный поток для измерения пинга до 1.1.1.1"""
    ping_result = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.running = True

    def run(self):
        while self.running:
            try:
                # Используем ping с одной отправкой пакета (Windows)
                result = subprocess.run(
                    ["ping", "-n", "1", "1.1.1.1"],
                    capture_output=True,
                    text=True,
                    timeout=2,
                    encoding='utf-8',
                    errors='ignore'
                )
                # Ищем время в ответе ping (поддержка английского и русского)
                # Английский: time=123ms, время=123ms
                match = re.search(r'(?:time|время)\s*=\s*(\d+)', result.stdout, re.IGNORECASE)
                if match:
                    time_ms = match.group(1)
                    self.ping_result.emit(f"{time_ms} ms")
                else:
                    self.ping_result.emit("---")
            except:
                self.ping_result.emit("---")
            time.sleep(2)  # Пинг каждые 2 секунды

    def stop(self):
        self.running = False


# ==================== ГЛАВНОЕ ОКНО ====================
class CyberHUD(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CyberHUD Desktop Monitor")
        self.setFixedWidth(320)
        self.setFixedHeight(480)  # Высота будет подстраиваться под контент
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # Переменные для перетаскивания окна
        self.drag_pos = None

        # Цвета темы (по умолчанию кибер-циан)
        self.theme_colors = {
            "cyber": "#00F0FF",
            "matrix": "#00FF66",
            "amber": "#F59E0B"
        }
        self.current_theme = "cyber"
        self.accent_color = self.theme_colors[self.current_theme]

        # Данные сети для вычисления скорости
        self.last_net_io = psutil.net_io_counters()
        self.last_time = time.time()

        # Инициализация UI
        self.init_ui()
        self.init_tray()

        # Таймер обновления данных (1 секунда)
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_stats)
        self.update_timer.start(1000)

        # Поток для пинга
        self.ping_thread = PingThread()
        self.ping_thread.ping_result.connect(self.update_ping)
        self.ping_thread.start()

        # Применяем эффекты
        self.apply_styles()

    def init_ui(self):
        # Главный вертикальный лейаут
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        # ===== Заголовок с кнопками управления =====
        header_layout = QHBoxLayout()
        # Левый блок: заголовок и время
        self.title_label = QLabel("CYBERHUD // SYS MONITOR")
        self.title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.time_label = QLabel("00:00:00")
        self.time_label.setStyleSheet("font-size: 12px; opacity: 0.8;")
        self.uptime_label = QLabel("Uptime: --")
        self.uptime_label.setStyleSheet("font-size: 11px; opacity: 0.7;")

        left_header = QVBoxLayout()
        left_header.addWidget(self.title_label)
        left_header.addWidget(self.time_label)
        left_header.addWidget(self.uptime_label)

        # Правый блок: кнопки управления
        button_layout = QHBoxLayout()
        self.topmost_btn = QPushButton("🔒")
        self.topmost_btn.setFixedSize(24, 24)
        self.topmost_btn.setCheckable(True)
        self.topmost_btn.setChecked(True)
        self.topmost_btn.clicked.connect(self.toggle_topmost)
        self.topmost_btn.setToolTip("Поверх всех окон")

        self.theme_btn = QPushButton("🎨")
        self.theme_btn.setFixedSize(24, 24)
        self.theme_btn.clicked.connect(self.switch_theme)
        self.theme_btn.setToolTip("Сменить тему")

        self.close_btn = QPushButton("×")
        self.close_btn.setFixedSize(24, 24)
        self.close_btn.clicked.connect(self.hide_window)
        self.close_btn.setToolTip("Скрыть в трей")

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
        cpu_group = self.create_stat_group("CPU", "percent", "GHz", "cores")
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
        ram_group["layout"].addWidget(self.ram_percent_label)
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

        self.setLayout(main_layout)

        # Включаем поверх всех окон по умолчанию
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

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
        color: rgba(255, 255, 255, 0.8);
        """
        self.time_label.setStyleSheet(time_style)
        self.uptime_label.setStyleSheet(time_style)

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
        self.topmost_btn.setStyleSheet(button_style)
        self.theme_btn.setStyleSheet(button_style)
        self.close_btn.setStyleSheet(button_style)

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

    def init_tray(self):
        """Инициализирует иконку в системном трее"""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon.fromTheme("system-monitor"))

        tray_menu = QMenu()
        show_action = tray_menu.addAction("Показать CyberHUD")
        show_action.triggered.connect(self.show)
        hide_action = tray_menu.addAction("Скрыть")
        hide_action.triggered.connect(self.hide_window)
        tray_menu.addSeparator()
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
                self.show()

    def toggle_topmost(self):
        """Переключает режим 'Поверх всех окон'"""
        on_top = self.topmost_btn.isChecked()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, on_top)
        self.show()
        self.topmost_btn.setText("🔒" if on_top else "📄")
        self.topmost_btn.setToolTip("Поверх всех окон" if on_top else "На рабочем столе")

    def switch_theme(self):
        """Циклически переключает цветовую тему"""
        themes = list(self.theme_colors.keys())
        idx = themes.index(self.current_theme)
        self.current_theme = themes[(idx + 1) % len(themes)]
        self.accent_color = self.theme_colors[self.current_theme]
        self.apply_styles()

    def hide_window(self):
        """Скрывает окно в трей"""
        self.hide()

    def quit_app(self):
        """Завершает приложение"""
        self.update_timer.stop()
        self.ping_thread.stop()
        self.ping_thread.wait()
        self.tray_icon.hide()
        QApplication.quit()

    def closeEvent(self, event):
        """Обработка закрытия окна"""
        self.hide_window()
        event.ignore()  # Не закрываем приложение, а скрываем в трей

    # ===== ОБНОВЛЕНИЕ ДАННЫХ =====
    def update_stats(self):
        """Обновляет все показатели"""
        try:
            # Время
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
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_freq = psutil.cpu_freq()
            cpu_freq_str = f"{cpu_freq.current:.1f}" if cpu_freq else "--"
            self.cpu_percent_label.setText(f"{cpu_percent:.1f}%")
            self.cpu_freq_label.setText(f"{cpu_freq_str} GHz")
            self.cpu_cores_label.setText(f"{psutil.cpu_count(logical=False)} cores")
            self.cpu_bar.setValue(int(cpu_percent))
        except Exception as e:
            print(f"Ошибка обновления CPU: {e}")
            self.cpu_percent_label.setText("--%")
            self.cpu_freq_label.setText("-- GHz")
            self.cpu_cores_label.setText("-- cores")
            self.cpu_bar.setValue(0)

        try:
            # RAM
            mem = psutil.virtual_memory()
            used_gb = mem.used / (1024**3)
            total_gb = mem.total / (1024**3)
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

        try:
            # DISK (C:)
            disk = psutil.disk_usage("C:\\")
            used_disk = disk.used / (1024**3)
            free_disk = disk.free / (1024**3)
            self.disk_used_label.setText(f"{used_disk:.1f} GB")
            self.disk_free_label.setText(f"{free_disk:.1f} GB")
            self.disk_percent_label.setText(f"{disk.percent:.1f}%")
            self.disk_bar.setValue(int(disk.percent))
        except:
            self.disk_used_label.setText("--")
            self.disk_free_label.setText("--")
            self.disk_percent_label.setText("--%")
            self.disk_bar.setValue(0)

        try:
            # NETWORK скорость
            net_io = psutil.net_io_counters()
            now_time = time.time()
            dt = now_time - self.last_time
            if dt > 0:
                down_mb = (net_io.bytes_recv - self.last_net_io.bytes_recv) / (1024**2) / dt
                up_mb = (net_io.bytes_sent - self.last_net_io.bytes_sent) / (1024**2) / dt
                self.net_down_label.setText(f"↓ {down_mb:.2f} MB/s")
                self.net_up_label.setText(f"↑ {up_mb:.2f} MB/s")
                self.last_net_io = net_io
                self.last_time = now_time
        except Exception as e:
            print(f"Ошибка обновления сети: {e}")
            self.net_down_label.setText("↓ -- MB/s")
            self.net_up_label.setText("↑ -- MB/s")

        try:
            # TOP PROCESSES
            procs = []
            for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    cpu = p.info['cpu_percent']
                    mem = p.info['memory_percent']
                    name = p.info['name'] or "Unknown"
                    if cpu is not None and mem is not None:
                        procs.append((name, cpu, mem))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            # Сортируем по использованию CPU, потом RAM
            procs.sort(key=lambda x: (x[1], x[2]), reverse=True)
            top3 = procs[:3]
            labels = [self.top1_label, self.top2_label, self.top3_label]
            for i, (name, cpu, mem) in enumerate(top3):
                # Обрезаем имя процесса если слишком длинное
                display_name = name[:15] + "..." if len(name) > 15 else name
                labels[i].setText(f"{i+1}. {display_name} (CPU:{cpu:.1f}%, RAM:{mem:.1f}%)")
            for i in range(len(top3), 3):
                labels[i].setText(f"{i+1}. --")
        except Exception as e:
            print(f"Ошибка обновления процессов: {e}")
            self.top1_label.setText("1. --")
            self.top2_label.setText("2. --")
            self.top3_label.setText("3. --")

    def update_ping(self, ping_str):
        """Обновляет значение пинга из отдельного потока"""
        self.ping_label.setText(f"ping: {ping_str}")

    # ===== СОБЫТИЯ МЫШИ ДЛЯ ПЕРЕТАСКИВАНИЯ =====
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.drag_pos:
            delta = event.globalPosition().toPoint() - self.drag_pos
            self.move(self.pos() + delta)
            self.drag_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self.drag_pos = None

    # ===== КАСТОМНАЯ ОТРИСОВКА ФОНА =====
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Полупрозрачный тёмный фон с закруглёнными углами
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), 14, 14)

        # Фон
        painter.fillPath(path, QColor(15, 18, 25, 225))

        # Тонкая неоновая рамка
        pen = QPen(QColor(0, 240, 255, 90), 1)
        painter.setPen(pen)
        painter.drawPath(path)


# ==================== ТОЧКА ВХОДА ====================
if __name__ == "__main__":
    import traceback
    sys.excepthook = lambda exc_type, exc_value, exc_traceback: (
        print("".join(traceback.format_exception(exc_type, exc_value, exc_traceback))),
        sys.exit(1)
    )
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Загружаем иконку (если есть)
    # Если нет файла иконки, оставляем стандартную

    window = CyberHUD()
    window.show()

    sys.exit(app.exec())