# gui/seating_plans_window.py

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QLabel, QMessageBox, QHeaderView,
    QGroupBox, QComboBox, QTextEdit, QScrollArea, QFrame, QGridLayout
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from database.database_manager import DatabaseManager
from logic.seating_planner import SeatingPlanner


class SeatingPlansWindow(QMainWindow):
    def __init__(self, sonuc_table, bolum_id):
        super().__init__()
        self.sonuc_table = sonuc_table
        self.bolum_id = bolum_id
        self.seating_planner = None
        self.current_plan = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle("Oturma Planları")
        self.setMinimumSize(1000, 700)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Başlık
        title_label = QLabel("🪑 Oturma Planları Yönetimi")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; padding: 10px;")
        layout.addWidget(title_label)
        
        # Sınav seçimi
        sinav_group = QGroupBox("Sınav Seçimi")
        sinav_layout = QHBoxLayout(sinav_group)
        
        sinav_layout.addWidget(QLabel("Sınav Seçin:"))
        self.sinav_combobox = QComboBox()
        self.sinav_combobox.currentIndexChanged.connect(self.on_sinav_selected)
        sinav_layout.addWidget(self.sinav_combobox)
        sinav_layout.addStretch()
        
        # Oturma planı oluştur butonu
        self.plan_olustur_button = QPushButton("🪑 Oturma Planı Oluştur")
        self.plan_olustur_button.clicked.connect(self.create_seating_plan)
        self.plan_olustur_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        sinav_layout.addWidget(self.plan_olustur_button)
        
        layout.addWidget(sinav_group)
        
        # Oturma planı görüntüleme alanı
        self.plan_display_area = QScrollArea()
        self.plan_display_area.setWidgetResizable(True)
        self.plan_display_area.setMinimumHeight(400)
        
        # Plan widget'ı
        self.plan_widget = QWidget()
        self.plan_layout = QVBoxLayout(self.plan_widget)
        self.plan_display_area.setWidget(self.plan_widget)
        
        layout.addWidget(self.plan_display_area)
        
        # Alt butonlar
        button_layout = QHBoxLayout()
        
        self.pdf_export_button = QPushButton("📄 PDF Olarak Kaydet")
        self.pdf_export_button.clicked.connect(self.export_to_pdf)
        self.pdf_export_button.setEnabled(False)
        self.pdf_export_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        
        self.kapat_button = QPushButton("❌ Kapat")
        self.kapat_button.clicked.connect(self.close)
        self.kapat_button.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        
        button_layout.addWidget(self.pdf_export_button)
        button_layout.addStretch()
        button_layout.addWidget(self.kapat_button)
        
        layout.addLayout(button_layout)
        
        # Başlangıç verilerini yükle
        self.populate_sinav_combobox()

    def populate_sinav_combobox(self):
        """Sınav combobox'ını doldurur"""
        self.sinav_combobox.clear()
        self.sinav_combobox.addItem("Sınav seçin...", -1)
        
        for row in range(self.sonuc_table.rowCount()):
            tarih = self.sonuc_table.item(row, 0).text()
            saat = self.sonuc_table.item(row, 1).text()
            ders_kodu = self.sonuc_table.item(row, 2).text()
            ders_adi = self.sonuc_table.item(row, 3).text()
            derslikler = self.sonuc_table.item(row, 4).text()
            
            sinav_text = f"{tarih} {saat} - {ders_kodu} ({ders_adi})"
            sinav_data = {
                'row': row,
                'tarih': tarih,
                'saat': saat,
                'ders_kodu': ders_kodu,
                'ders_adi': ders_adi,
                'derslikler': derslikler
            }
            
            self.sinav_combobox.addItem(sinav_text, sinav_data)

    def on_sinav_selected(self, index):
        """Sınav seçildiğinde çağrılır"""
        if index == 0:  # "Sınav seçin..." seçildi
            self.clear_plan_display()
            return
        
        sinav_data = self.sinav_combobox.currentData()
        if sinav_data:
            self.current_sinav_data = sinav_data
            self.plan_olustur_button.setEnabled(True)

    def create_seating_plan(self):
        """Seçili sınav için oturma planı oluşturur"""
        if not hasattr(self, 'current_sinav_data'):
            QMessageBox.warning(self, "Sınav Seçilmedi", "Lütfen bir sınav seçin.")
            return
        
        try:
            # Veritabanından derslik ve öğrenci bilgilerini al
            db = DatabaseManager()
            
            # Derslik bilgilerini al
            derslikler = db.get_all_derslikler_by_bolum(self.bolum_id)
            derslik_list = []
            for derslik in derslikler:
                # Veri formatını kontrol et (id, ad, kapasite, enine_sira, boyuna_sira)
                if len(derslik) >= 6:
                    derslik_list.append({
                        'id': derslik[0],
                        'ad': derslik[1],
                        'kapasite': derslik[2],
                        'enine_sira': derslik[3],
                        'boyuna_sira': derslik[4]
                    })
                else:
                    # Eski format için fallback
                    derslik_list.append({
                        'id': derslik[0],
                        'ad': derslik[1],
                        'kapasite': derslik[2],
                        'enine_sira': 7,  # Varsayılan değer
                        'boyuna_sira': 9   # Varsayılan değer
                    })
            
            # Gerçek öğrenci listesini al
            ogrenci_listesi = self._get_real_student_list()
            
            
            db.close()
            
            # SeatingPlanner oluştur
            self.seating_planner = SeatingPlanner(derslik_list, ogrenci_listesi)
            
            # Oturma planını oluştur
            sinav_bilgisi = {
                'tarih': self.current_sinav_data['tarih'],
                'saat': self.current_sinav_data['saat'],
                'ad': self.current_sinav_data['ders_adi'],
                'derslikler': self.current_sinav_data['derslikler']
            }
            
            # Mock ders_id (gerçek uygulamada tablodan alınacak)
            ders_id = 1
            
            self.current_plan, hata = self.seating_planner.create_seating_plan(sinav_bilgisi, ders_id)
            
            if hata:
                QMessageBox.critical(self, "Hata", f"Oturma planı oluşturulamadı: {hata}")
                return
            
            # Planı görüntüle
            self.display_seating_plan()
            self.pdf_export_button.setEnabled(True)
            
            QMessageBox.information(self, "Başarılı", "Oturma planı başarıyla oluşturuldu!")
            
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Oturma planı oluşturulurken hata: {str(e)}")

    def _get_real_student_list(self):
        """Gerçek öğrenci listesini veritabanından alır"""
        try:
            db = DatabaseManager()
            
            # Seçili sınavın ders ID'sini al
            sinav_data = self.current_sinav_data
            ders_kodu = sinav_data.get('ders_kodu', '')
            
            # Ders ID'sini bul
            ders_id = None
            dersler = db.get_all_dersler_by_bolum(self.bolum_id)
            for d_id, d_kod, d_ad in dersler:
                if d_kod == ders_kodu:
                    ders_id = d_id
                    break
            
            if not ders_id:
                db.close()
                return []
            
            # Bu dersi alan öğrencileri al
            ogrenciler = db.get_students_by_ders_id(ders_id)
            db.close()
            
            # Formatı düzenle
            ogrenci_listesi = []
            for ogrenci_no, ad_soyad in ogrenciler:
                ogrenci_listesi.append({
                    'ogrenci_no': ogrenci_no,
                    'ad_soyad': ad_soyad
                })
            
            return ogrenci_listesi
            
        except Exception as e:
            return []


    def display_seating_plan(self):
        """Oturma planını görüntüler"""
        if not self.current_plan:
            return
        
        # Mevcut içeriği temizle
        self.clear_plan_display()
        
        # Sınav bilgileri
        sinav_info = QLabel(f"""
        <h2>📋 {self.current_plan['sinav_bilgisi']['ad']}</h2>
        <p><b>Tarih:</b> {self.current_plan['sinav_bilgisi']['tarih']}</p>
        <p><b>Saat:</b> {self.current_plan['sinav_bilgisi']['saat']}</p>
        <p><b>Oluşturma Tarihi:</b> {self.current_plan['olusturma_tarihi']}</p>
        """)
        sinav_info.setStyleSheet("background-color: #ecf0f1; padding: 15px; border-radius: 5px; margin: 10px;")
        self.plan_layout.addWidget(sinav_info)
        
        # Her derslik için oturma planı
        for derslik in self.current_plan['derslikler']:
            derslik_group = QGroupBox(f"🏫 {derslik['derslik_adi']}")
            derslik_layout = QVBoxLayout(derslik_group)
            
            # Derslik bilgileri
            derslik_info = QLabel(f"""
            <b>Kapasite:</b> {derslik['kapasite']} | 
            <b>Boyut:</b> {derslik['enine_sira']}x{derslik['boyuna_sira']} | 
            <b>Öğrenci Sayısı:</b> {derslik['toplam_ogrenci']}
            """)
            derslik_layout.addWidget(derslik_info)
            
            # Oturma tablosu
            table = QTableWidget(len(derslik['oturma_yerleri']), 5)
            table.setHorizontalHeaderLabels(["Öğrenci No", "Ad Soyad", "Sıra", "Sütun", "Pozisyon"])
            table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            
            for row, oturma_yeri in enumerate(derslik['oturma_yerleri']):
                table.setItem(row, 0, QTableWidgetItem(oturma_yeri['ogrenci_no']))
                table.setItem(row, 1, QTableWidgetItem(oturma_yeri['ad_soyad']))
                table.setItem(row, 2, QTableWidgetItem(str(oturma_yeri['sira'])))
                table.setItem(row, 3, QTableWidgetItem(str(oturma_yeri['sutun'])))
                table.setItem(row, 4, QTableWidgetItem(oturma_yeri['pozisyon']))
            
            derslik_layout.addWidget(table)
            self.plan_layout.addWidget(derslik_group)

    def clear_plan_display(self):
        """Plan görüntüleme alanını temizler"""
        while self.plan_layout.count():
            child = self.plan_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def export_to_pdf(self):
        """Oturma planını PDF olarak dışa aktarır"""
        if not self.current_plan:
            QMessageBox.warning(self, "Plan Yok", "Önce bir oturma planı oluşturun.")
            return
        
        from PyQt6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getSaveFileName(
            self, "PDF Olarak Kaydet", "oturma_plani.pdf", "PDF Dosyaları (*.pdf)"
        )
        
        if file_path:
            if self.seating_planner:
                success, message = self.seating_planner.export_to_pdf(self.current_plan, file_path)
                if success:
                    QMessageBox.information(self, "Başarılı", f"PDF başarıyla kaydedildi:\n{file_path}")
                else:
                    QMessageBox.critical(self, "Hata", f"PDF kaydedilemedi: {message}")
            else:
                QMessageBox.warning(self, "Hata", "Oturma planı oluşturulmamış.")
