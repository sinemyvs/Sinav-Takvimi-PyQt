# logic/auth.py
from database.database_manager import DatabaseManager


class Authenticator:
    def check_credentials(self, email, password):
        db_manager = DatabaseManager()
        result = db_manager.check_credentials(email, password)
        db_manager.close()
        return result



#### **Dosya 3: `gui/login_window.py` (Tam ve Son Hali, Hata Yakalayıcılı)**


# gui/login_window.py
import sys, traceback
from PyQt6.QtWidgets import QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox
from logic.auth import Authenticator
from gui.coordinator_main_window import CoordinatorMainWindow


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.admin_window = None
        self.coordinator_window = None
        self.authenticator = Authenticator()
        self.initUI()

    def initUI(self):
        self.setWindowTitle("Sınav Takvimi Sistemi - Giriş")
        self.resize(350, 200)
        layout = QVBoxLayout()
        self.email_entry = QLineEdit(placeholderText="E-posta Adresi")
        self.password_entry = QLineEdit(placeholderText="Şifre", echoMode=QLineEdit.EchoMode.Password)
        self.login_button = QPushButton("Giriş Yap")
        layout.addWidget(self.email_entry);
        layout.addWidget(self.password_entry);
        layout.addWidget(self.login_button)
        self.setLayout(layout)
        self.login_button.clicked.connect(self.handle_login)
        self.email_entry.setText("bm.koord@kocaeli.edu.tr")
        self.password_entry.setText("koord123")

    def handle_login(self):
        user_info = self.authenticator.check_credentials(self.email_entry.text(), self.password_entry.text())
        if user_info:
            self.open_main_application(user_info[0], user_info[1])
        else:
            QMessageBox.critical(self, "Giriş Hatası", "E-posta veya şifre yanlış.")

    def open_main_application(self, role, bolum_id):
        try:
            if role == "Bölüm Koordinatörü":
                self.coordinator_window = CoordinatorMainWindow(bolum_id)
                self.coordinator_window.show()
                self.hide()
            else:
                QMessageBox.information(self, "Giriş Başarılı", "Admin paneli henüz oluşturulmadı.")
        except Exception:
            error_message = f"Ana pencere açılamadı:\n\n{traceback.format_exc()}"
            QMessageBox.critical(self, "Kritik Hata", error_message)
            self.close()