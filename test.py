import sys
import traceback

try:
    from PyQt6.QtWidgets import QApplication
    print("PyQt6 imported")
except Exception as e:
    print(f"PyQt6 import error: {e}")
    traceback.print_exc()
    sys.exit(1)

try:
    import psutil
    print("psutil imported")
except Exception as e:
    print(f"psutil import error: {e}")
    traceback.print_exc()
    sys.exit(1)

# Try to import our main class
try:
    from CyberHUD import CyberHUD
    print("CyberHUD class imported")
except Exception as e:
    print(f"CyberHUD import error: {e}")
    traceback.print_exc()
    sys.exit(1)

print("All imports successful")