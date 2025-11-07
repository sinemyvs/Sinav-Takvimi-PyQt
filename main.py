# Ana program dosyası
# Bu dosya uygulamayı başlatır

import sys
from PyQt6.QtWidgets import QApplication
from gui.login_window import LoginWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Stil dosyasını yüklemeye çalış
    try:
        with open('style.qss', 'r') as f:
            style_sheet = f.read()
            app.setStyleSheet(style_sheet)
    except FileNotFoundError:
        pass  # Stil dosyası yoksa varsayılan stil kullan
    
    # Giriş ekranını aç
    login_window = LoginWindow()
    login_window.show()

    sys.exit(app.exec())