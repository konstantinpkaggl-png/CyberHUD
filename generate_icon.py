#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор иконки для CyberHUD Desktop Monitor.
Создает стильную неоновую иконку в стиле киберпанк-монитора.
"""

from PIL import Image, ImageDraw, ImageFont
import math
import os

def create_cyberhud_icon():
    """Создает иконку 256x256 в стиле киберпанк-монитора"""
    size = 256
    # Создаем изображение с альфа-каналом
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Центр и радиусы
    center = size // 2
    outer_radius = size // 2 - 10
    inner_radius = outer_radius - 30
    middle_radius = (outer_radius + inner_radius) // 2
    
    # Цвета неоновой темы
    neon_cyan = (0, 240, 255, 255)
    neon_purple = (180, 0, 255, 255)
    dark_bg = (15, 18, 25, 200)
    
    # 1. Внешнее кольцо (радар/монитор)
    for i in range(0, 360, 5):
        angle = math.radians(i)
        x1 = center + int(outer_radius * math.cos(angle))
        y1 = center + int(outer_radius * math.sin(angle))
        x2 = center + int((outer_radius - 8) * math.cos(angle))
        y2 = center + int((outer_radius - 8) * math.sin(angle))
        
        # Градиент цвета по углу
        r = int(neon_cyan[0] * (1 - i/360) + neon_purple[0] * (i/360))
        g = int(neon_cyan[1] * (1 - i/360) + neon_purple[1] * (i/360))
        b = int(neon_cyan[2] * (1 - i/360) + neon_purple[2] * (i/360))
        color = (r, g, b, 200)
        
        draw.line([x1, y1, x2, y2], fill=color, width=2)
    
    # 2. Внутреннее кольцо (сектора монитора)
    for i in range(0, 360, 30):
        angle = math.radians(i)
        x1 = center + int(inner_radius * math.cos(angle))
        y1 = center + int(inner_radius * math.sin(angle))
        x2 = center + int(middle_radius * math.cos(angle))
        y2 = center + int(middle_radius * math.sin(angle))
        
        draw.line([x1, y1, x2, y2], fill=neon_cyan, width=3)
    
    # 3. Центральный круг (радарный экран)
    draw.ellipse(
        [center - inner_radius, center - inner_radius,
         center + inner_radius, center + inner_radius],
        outline=neon_cyan, width=3
    )
    
    # 4. Сканирующая линия (анимированный эффект)
    scan_angle = 45  # Фиксированный угол для иконки
    scan_length = inner_radius - 10
    x_scan = center + int(scan_length * math.cos(math.radians(scan_angle)))
    y_scan = center + int(scan_length * math.sin(math.radians(scan_angle)))
    
    draw.line([center, center, x_scan, y_scan], 
              fill=(0, 255, 180, 220), width=4)
    
    # 5. Точки данных (символизирующие процессы)
    for i in range(0, 360, 72):
        angle = math.radians(i + 18)
        point_radius = inner_radius - 20
        x_point = center + int(point_radius * math.cos(angle))
        y_point = center + int(point_radius * math.sin(angle))
        
        draw.ellipse(
            [x_point - 4, y_point - 4, x_point + 4, y_point + 4],
            fill=neon_purple, outline=neon_cyan, width=1
        )
    
    # 6. Текст "HUD" в центре (упрощенный)
    try:
        # Попробуем использовать системный шрифт
        font = ImageFont.truetype("arial.ttf", 32)
    except:
        font = ImageFont.load_default()
    
    # Тень текста
    draw.text((center - 20 + 2, center - 16 + 2), "HUD", 
              font=font, fill=(0, 0, 0, 150))
    # Основной текст
    draw.text((center - 20, center - 16), "HUD", 
              font=font, fill=neon_cyan)
    
    return img

def save_icon():
    """Сохраняет иконку в форматах PNG и ICO"""
    # Создаем папки если нет
    os.makedirs("icons", exist_ok=True)
    
    # Генерируем иконку
    img = create_cyberhud_icon()
    
    # Сохраняем PNG (256x256)
    png_path = "icons/cyberhud_256.png"
    img.save(png_path, "PNG")
    print(f"Создан PNG: {png_path}")
    
    # Сохраняем ICO (несколько размеров)
    ico_sizes = [(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)]
    
    # Для ICO нужно преобразовать в режим 'RGBA' и сохранить все размеры
    icon_images = []
    for size in ico_sizes:
        resized = img.resize(size, Image.Resampling.LANCZOS)
        icon_images.append(resized)
    
    # Сохраняем как ICO
    ico_path = "icon.ico"
    icon_images[0].save(ico_path, format='ICO', sizes=ico_sizes, append_images=icon_images[1:])
    print(f"Создан ICO: {ico_path}")
    
    # Также создаем маленькую версию для трея (32x32)
    tray_img = img.resize((32, 32), Image.Resampling.LANCZOS)
    tray_path = "icons/cyberhud_tray_32.png"
    tray_img.save(tray_path, "PNG")
    print(f"Создан трей-иконка: {tray_path}")
    
    return ico_path, png_path

if __name__ == "__main__":
    print("Генерация иконки CyberHUD...")
    ico_path, png_path = save_icon()
    print(f"Готово! Иконка сохранена как {ico_path}")
    print("Используйте icon.ico для сборки EXE через PyInstaller.")