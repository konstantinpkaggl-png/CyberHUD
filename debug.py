import sys
import traceback

def main():
    try:
        from CyberHUD import CyberHUD
        print("Класс CyberHUD успешно импортирован")
    except Exception as e:
        print(f"Ошибка импорта CyberHUD: {e}")
        traceback.print_exc()
        return

    try:
        from PyQt6.QtWidgets import QApplication
        app = QApplication(sys.argv)
        app.setQuitOnLastWindowClosed(False)
        print("QApplication создан")
        
        window = CyberHUD()
        print("Окно CyberHUD создано")
        
        window.show()
        print("Окно показано")
        
        sys.exit(app.exec())
    except Exception as e:
        print(f"Ошибка при запуске: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    main()