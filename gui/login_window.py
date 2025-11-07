# Giriş ekranı
# Kullanıcı girişi yapılır

import sys, traceback
from PyQt6.QtWidgets import QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox, QHBoxLayout
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from logic.auth import Authenticator
from gui.coordinator_main_window import CoordinatorMainWindow
from gui.admin_main_window import AdminMainWindow

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.admin_window = None
        self.coordinator_window = None
        self.authenticator = Authenticator()
        self.initUI()

    def initUI(self):
        self.setWindowTitle("Sınav Takvimi Sistemi - Giriş")
        self.resize(400, 300)
        
        # Ana layout
        main_layout = QVBoxLayout()
        
        # Logo için layout
        logo_layout = QHBoxLayout()
        logo_label = QLabel()
        try:
            # Logo dosyasını yükle
            pixmap = QPixmap("logo.png")
            if not pixmap.isNull():
                # Logoyu uygun boyuta ölçekle (maksimum 150x150)
                scaled_pixmap = pixmap.scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                logo_label.setPixmap(scaled_pixmap)
                logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            else:
                logo_label.setText("Logo Yüklenemedi")
                logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        except Exception as e:
            logo_label.setText("Logo Yüklenemedi")
            logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        logo_layout.addWidget(logo_label)
        logo_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Giriş formu
        form_layout = QVBoxLayout()
        self.email_entry = QLineEdit(placeholderText="E-posta Adresi")
        self.password_entry = QLineEdit(placeholderText="Şifre", echoMode=QLineEdit.EchoMode.Password)
        self.login_button = QPushButton("Giriş Yap")
        
        # Form elemanlarını ekle
        form_layout.addWidget(self.email_entry)
        form_layout.addWidget(self.password_entry)
        form_layout.addWidget(self.login_button)
        
        # Ana layout'a ekle
        main_layout.addLayout(logo_layout)
        main_layout.addLayout(form_layout)
        
        # Boşluk ekle
        main_layout.addStretch()
        
        self.setLayout(main_layout)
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
            if role == "Admin":
                # Admin paneli artık oluşturuldu, bu satırları aktif ediyoruz
                self.admin_window = AdminMainWindow()
                self.admin_window.show()
                self.hide()

            elif role == "Bölüm Koordinatörü":
                self.coordinator_window = CoordinatorMainWindow(bolum_id)
                self.coordinator_window.show()
                self.hide()

        except Exception:
            # Herhangi bir hata olursa göster
            error_message = f"Ana pencere açılamadı:\n\n{traceback.format_exc()}"
            QMessageBox.critical(self, "Kritik Hata", error_message)
            self.close()