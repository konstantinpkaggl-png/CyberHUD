@echo off
REM CyberHUD Desktop Monitor - сборка в один исполняемый файл без консоли
echo Сборка CyberHUD.exe с помощью PyInstaller...

REM Создаём папку dist если её нет
if not exist dist mkdir dist

REM Используем иконку если она есть
set ICON_OPTION=
if exist "icon.ico" (
    set ICON_OPTION=--icon=icon.ico
    echo Используется иконка: icon.ico
) else (
    echo Иконка не найдена, сборка без неё.
)

REM Указываем опции PyInstaller (без консоли, одно окно)
pyinstaller --noconfirm --onefile --windowed --noconsole %ICON_OPTION% --name CyberHUD CyberHUD.py

REM Проверяем результат
if exist "dist\CyberHUD.exe" (
    echo Успешно! Исполняемый файл создан: dist\CyberHUD.exe
    
    REM Копируем на рабочий стол пользователя
    set DESKTOP=%USERPROFILE%\Desktop\CyberHUD.exe
    copy "dist\CyberHUD.exe" "%DESKTOP%" > nul
    if errorlevel 1 (
        echo Не удалось скопировать на рабочий стол.
    ) else (
        echo Скопировано на рабочий стол: %DESKTOP%
    )
    
    REM Копируем файл конфигурации если его нет
    if not exist "config.json" (
        copy "config_example.json" "config.json" > nul 2>&1
    )
    
    echo.
    echo Сборка завершена! Запустите CyberHUD.exe с рабочего стола.
) else (
    echo Ошибка сборки.
)

pause