# Koordinatör ana ekranı
# Sınav programı oluşturma ve yönetim işlemleri

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QLabel, QLineEdit, QFormLayout,
    QMessageBox, QHeaderView, QFileDialog, QGroupBox, QComboBox, QDateEdit,
    QCheckBox, QSpinBox, QListWidget, QListWidgetItem
)
from PyQt6.QtCore import QDate, Qt
import pandas as pd
import re
import openpyxl
from database.database_manager import DatabaseManager
from logic.scheduler import Scheduler
from gui.seating_plan_window import SeatingPlanWindow

class CoordinatorMainWindow(QMainWindow):
    def __init__(self, bolum_id):
        super().__init__()
        self.bolum_id = bolum_id
        self.ders_listesi_path, self.ogrenci_listesi_path = "", ""
        self.seating_plan_window = None

        db = DatabaseManager()
        self.bolum_adi = db.get_bolum_adi_by_id(self.bolum_id)
        db.close()
        self.initUI()

    def initUI(self):
        self.setWindowTitle(f"Koordinatör Paneli - {self.bolum_adi}")
        self.setMinimumSize(1200, 800)
        central_widget = QWidget(); self.setCentralWidget(central_widget)
        
        # Ana layout
        main_layout = QVBoxLayout(central_widget)
        
        # Üst kısım: Başlık ve çıkış butonu
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel(f"Bölüm: {self.bolum_adi}"))
        header_layout.addStretch()
        
        # Çıkış butonu
        self.cikis_button = QPushButton("Çıkış")
        self.cikis_button.setStyleSheet("QPushButton { background-color: #dc3545; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #c82333; }")
        self.cikis_button.clicked.connect(self.logout)
        header_layout.addWidget(self.cikis_button)
        
        main_layout.addLayout(header_layout)
        
        # Tab widget
        self.tabs = QTabWidget()

        tabs_data = {
            "Sınav Oluşturma": self.create_sinav_olusturma_tab,
            "Derslik Yönetimi": self.create_derslik_yonetimi_tab, "Ders Listesi Yükleme": self.create_ders_listesi_tab,
            "Öğrenci Listesi Yükleme": self.create_ogrenci_listesi_tab
        }
        for name, func in tabs_data.items():
            tab = QWidget(); self.tabs.addTab(tab, name); func(tab)

        main_layout.addWidget(self.tabs)

    # ... Diğer create_..._tab fonksiyonları ve yardımcı fonksiyonlar buraya eklenecek ...
    # Aşağıda tam ve eksiksiz hali bulunmaktadır.

    def create_sinav_olusturma_tab(self, tab):
        layout = QHBoxLayout(tab)
        
        # Sol taraf: Kısıtlar
        kistler_group = QGroupBox("Kısıtlar (Gerekli Ayarlar)")
        kistler_layout = QVBoxLayout(kistler_group)
        
        # 1. Ders Seçimi
        ders_secim_group = QGroupBox("1. Programa Dahil Edilecek Dersler")
        ders_secim_layout = QVBoxLayout(ders_secim_group)
        
        # Ders listesi
        self.ders_secim_listesi = QListWidget()
        self.ders_secim_listesi.setMaximumHeight(200)
        ders_secim_layout.addWidget(self.ders_secim_listesi)
        
        # Ders seçim butonları
        ders_buton_layout = QHBoxLayout()
        self.tumunu_sec_button = QPushButton("Tümünü Seç")
        self.tumunu_sec_button.clicked.connect(self.select_all_courses)
        self.hicbirini_secme_button = QPushButton("Hiçbirini Seçme")
        self.hicbirini_secme_button.clicked.connect(self.deselect_all_courses)
        ders_buton_layout.addWidget(self.tumunu_sec_button)
        ders_buton_layout.addWidget(self.hicbirini_secme_button)
        ders_secim_layout.addLayout(ders_buton_layout)
        
        # 2. Sınav Türü
        sinav_turu_group = QGroupBox("2. Sınav Türü")
        sinav_turu_layout = QFormLayout(sinav_turu_group)
        self.sinav_turu_combobox = QComboBox()
        self.sinav_turu_combobox.addItems(["Vize", "Final", "Bütünleme", "Quiz"])
        sinav_turu_layout.addRow("Sınav Türü:", self.sinav_turu_combobox)
        
        # 3. Sınav Tarihleri ve Günleri
        tarih_group = QGroupBox("3. Sınav Tarihleri ve Günleri")
        tarih_layout = QFormLayout(tarih_group)
        
        self.baslangic_tarihi = QDateEdit(calendarPopup=True, date=QDate.currentDate())
        self.bitis_tarihi = QDateEdit(calendarPopup=True, date=QDate.currentDate().addDays(7))
        
        # Dahil olmayan günler
        dahil_olmayan_gunler_layout = QHBoxLayout()
        self.cumartesi_check = QCheckBox("Cumartesi")
        self.pazar_check = QCheckBox("Pazar")
        dahil_olmayan_gunler_layout.addWidget(self.cumartesi_check)
        dahil_olmayan_gunler_layout.addWidget(self.pazar_check)
        
        tarih_layout.addRow("Başlangıç Tarihi:", self.baslangic_tarihi)
        tarih_layout.addRow("Bitiş Tarihi:", self.bitis_tarihi)
        tarih_layout.addRow("Dahil Olmayan Günler:", dahil_olmayan_gunler_layout)
        
        # 4. Sınav ve Bekleme Süreleri
        sure_group = QGroupBox("4. Sınav ve Bekleme Süreleri")
        sure_layout = QFormLayout(sure_group)
        
        self.varsayilan_sure = QSpinBox(minimum=15, maximum=180, value=75, singleStep=5)
        self.varsayilan_bekleme = QSpinBox(minimum=0, maximum=60, value=15, singleStep=5)
        
        sure_layout.addRow("Varsayılan Sınav Süresi (dk):", self.varsayilan_sure)
        sure_layout.addRow("Sınav Arası Bekleme Süresi (dk):", self.varsayilan_bekleme)
        
        # 5. İstisna Süreler
        istisna_group = QGroupBox("5. İstisna Süreler")
        istisna_layout = QVBoxLayout(istisna_group)
        
        # İstisna ders seçimi
        istisna_ders_layout = QHBoxLayout()
        self.istisna_ders_combobox = QComboBox()
        self.istisna_ders_combobox.addItem("Ders seçin...", -1)
        self.istisna_sure_spinbox = QSpinBox(minimum=15, maximum=300, value=75, singleStep=5)
        self.istisna_ekle_button = QPushButton("Ekle")
        self.istisna_ekle_button.clicked.connect(self.add_exception_time)
        
        istisna_ders_layout.addWidget(QLabel("Ders:"))
        istisna_ders_layout.addWidget(self.istisna_ders_combobox)
        istisna_ders_layout.addWidget(QLabel("Süre (dk):"))
        istisna_ders_layout.addWidget(self.istisna_sure_spinbox)
        istisna_ders_layout.addWidget(self.istisna_ekle_button)
        
        # İstisna listesi
        self.istisna_listesi = QListWidget()
        self.istisna_listesi.setMaximumHeight(100)
        
        istisna_layout.addLayout(istisna_ders_layout)
        istisna_layout.addWidget(self.istisna_listesi)
        
        # 6. Ek Kısıtlar
        ek_kistlar_group = QGroupBox("6. Ek Kısıtlar")
        ek_kistlar_layout = QVBoxLayout(ek_kistlar_group)
        
        self.ayni_zamanda_sinav_yok_check = QCheckBox("Aynı zamanda sınav yapılmasın")
        self.ayni_zamanda_sinav_yok_check.setToolTip("Bu seçenek aktif olduğunda hiçbir dersin sınavı aynı anda olamaz")
        ek_kistlar_layout.addWidget(self.ayni_zamanda_sinav_yok_check)
        
        # Program oluştur butonu
        self.program_olustur_button = QPushButton("✨ Sınav Programını Oluştur ✨")
        self.program_olustur_button.clicked.connect(self.generate_schedule)
        self.program_olustur_button.setStyleSheet("""
            QPushButton {
                padding: 15px;
                font-size: 16px;
                font-weight: bold;
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        
        # Kısıtlar layout'unu doldur
        kistler_layout.addWidget(ders_secim_group)
        kistler_layout.addWidget(sinav_turu_group)
        kistler_layout.addWidget(tarih_group)
        kistler_layout.addWidget(sure_group)
        kistler_layout.addWidget(istisna_group)
        kistler_layout.addWidget(ek_kistlar_group)
        kistler_layout.addStretch()
        kistler_layout.addWidget(self.program_olustur_button)
        
        # Sağ taraf: Sonuçlar
        sonuclar_group = QGroupBox("Oluşturulan Sınav Programı")
        sonuclar_layout = QVBoxLayout(sonuclar_group)
        
        # Sonuç tablosu
        self.sonuc_table = QTableWidget(0, 6)
        self.sonuc_table.setHorizontalHeaderLabels([
            "Tarih", "Saat", "Ders Kodu", "Ders Adı", "Derslik(ler)", "Öğrenci Sayısı"
        ])
        self.sonuc_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.sonuc_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.sonuc_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sonuc_table.itemDoubleClicked.connect(self.open_seating_plan)
        
        # Butonlar
        button_layout = QHBoxLayout()
        self.excel_aktar_button = QPushButton("📊 Excel'e Aktar")
        self.excel_aktar_button.clicked.connect(self.export_to_excel)
        self.excel_aktar_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
        """)
        
        self.oturma_plani_button = QPushButton("🪑 Oturma Planları")
        self.oturma_plani_button.clicked.connect(self.show_seating_plans)
        self.oturma_plani_button.setStyleSheet("""
            QPushButton {
                background-color: #e67e22;
                color: white;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #d35400;
            }
        """)
        
        button_layout.addWidget(self.excel_aktar_button)
        button_layout.addWidget(self.oturma_plani_button)
        button_layout.addStretch()
        
        sonuclar_layout.addWidget(self.sonuc_table)
        sonuclar_layout.addLayout(button_layout)
        
        # Ana layout
        layout.addWidget(kistler_group, 1)
        layout.addWidget(sonuclar_group, 2)
        
        # Başlangıç verilerini yükle
        self.populate_ders_secim_listesi()
        self.populate_istisna_ders_combobox()
        
        # Oturma planı butonunu başlangıçta pasif yap
        self.oturma_plani_button.setEnabled(False)

    def create_derslik_yonetimi_tab(self, tab):
        layout = QVBoxLayout(tab)
        
        # Üst kısım: Derslik ekleme formu
        form_group = QGroupBox("Derslik Ekleme")
        form_layout = QFormLayout(form_group)
        self.derslik_inputs = {f: QLineEdit() for f in ["Kodu", "Adı", "Kapasite", "Enine Sıra", "Boyuna Sıra", "Sıra Yapısı"]}
        for label, widget in self.derslik_inputs.items(): 
            form_layout.addRow(f"Derslik {label}:", widget)
        ekle_button = QPushButton("Derslik Ekle")
        ekle_button.clicked.connect(self.add_derslik)
        form_layout.addWidget(ekle_button)
        
        # Orta kısım: Derslik arama ve düzenleme
        search_group = QGroupBox("Derslik Arama ve Düzenleme")
        search_layout = QVBoxLayout(search_group)
        
        # Arama kısmı
        search_form = QWidget()
        search_form_layout = QHBoxLayout(search_form)
        self.derslik_arama_input = QLineEdit(placeholderText="Derslik kodu veya ID girin...")
        arama_button = QPushButton("Ara")
        arama_button.clicked.connect(self.search_derslik)
        search_form_layout.addWidget(QLabel("Derslik Kodu/ID:"))
        search_form_layout.addWidget(self.derslik_arama_input)
        search_form_layout.addWidget(arama_button)
        
        # Derslik bilgileri gösterimi
        self.derslik_bilgi_label = QLabel("Derslik Bilgileri: -")
        self.derslik_bilgi_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
        
        # Görselleştirme butonu
        self.gorsellestir_button = QPushButton("Derslik Görselleştir")
        self.gorsellestir_button.setStyleSheet("QPushButton { background-color: #3498db; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #2980b9; }")
        self.gorsellestir_button.clicked.connect(self.show_derslik_visualization)
        self.gorsellestir_button.setEnabled(False)
        
        search_layout.addWidget(search_form)
        search_layout.addWidget(self.derslik_bilgi_label)
        search_layout.addWidget(self.gorsellestir_button)
        
        # Alt kısım: Derslik listesi
        table_group = QGroupBox("Mevcut Derslikler")
        table_layout = QVBoxLayout(table_group)
        
        self.derslik_table = QTableWidget(0, 7)
        self.derslik_table.setHorizontalHeaderLabels(["ID", "Derslik Kodu", "Derslik Adı", "Kapasite", "Enine Sıra", "Boyuna Sıra", "Sıra Yapısı"])
        self.derslik_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.derslik_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.derslik_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.derslik_table.itemDoubleClicked.connect(self.on_derslik_double_click)
        
        button_layout = QHBoxLayout()
        sil_button = QPushButton("Seçili Dersliği Sil")
        sil_button.setStyleSheet("QPushButton { background-color: #e74c3c; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #c0392b; }")
        sil_button.clicked.connect(self.delete_derslik)
        
        duzenle_button = QPushButton("Seçili Dersliği Düzenle")
        duzenle_button.setStyleSheet("QPushButton { background-color: #f39c12; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #e67e22; }")
        duzenle_button.clicked.connect(self.edit_derslik)
        
        button_layout.addWidget(duzenle_button)
        button_layout.addWidget(sil_button)
        button_layout.addStretch()
        
        table_layout.addWidget(self.derslik_table)
        table_layout.addLayout(button_layout)
        
        # Layout'u düzenle
        layout.addWidget(form_group)
        layout.addWidget(search_group)
        layout.addWidget(table_group)
        
        self.load_derslikler()

    def create_file_upload_tab(self, tab, on_select, on_upload):
        layout = QVBoxLayout(tab)
        top_panel = QWidget(); top_layout = QHBoxLayout(top_panel)
        dosya_sec_button = QPushButton(f"Excel Dosyası Seç"); dosya_sec_button.clicked.connect(on_select)
        dosya_yolu_label = QLabel("Henüz dosya seçilmedi.")
        yukle_button = QPushButton("Verileri Sisteme Yükle"); yukle_button.clicked.connect(on_upload)
        top_layout.addWidget(dosya_sec_button); top_layout.addWidget(dosya_yolu_label, 1); top_layout.addWidget(yukle_button)
        layout.addWidget(top_panel)
        return dosya_yolu_label, layout

    def create_ders_listesi_tab(self, tab):
        self.ders_dosya_yolu_label, layout = self.create_file_upload_tab(tab, self.select_ders_listesi_file, self.upload_ders_listesi)
        
        # Ders arama bölümü
        search_group = QGroupBox("Ders Arama")
        search_layout = QVBoxLayout(search_group)
        
        # Ders seçimi
        ders_secim_layout = QHBoxLayout()
        ders_secim_layout.addWidget(QLabel("Ders Seçin:"))
        self.ders_secim_combobox = QComboBox()
        self.ders_secim_combobox.currentIndexChanged.connect(self.list_ogrenciler_for_ders)
        ders_secim_layout.addWidget(self.ders_secim_combobox)
        ders_secim_layout.addStretch()
        
        # Dersi alan öğrenciler tablosu
        self.dersteki_ogrenciler_table = QTableWidget(0, 2)
        self.dersteki_ogrenciler_table.setHorizontalHeaderLabels(["Öğrenci No", "Ad Soyad"])
        self.dersteki_ogrenciler_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.dersteki_ogrenciler_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        search_layout.addLayout(ders_secim_layout)
        search_layout.addWidget(self.dersteki_ogrenciler_table)
        
        # Ders listesi tablosu
        table_group = QGroupBox("Mevcut Dersler")
        table_layout = QVBoxLayout(table_group)
        
        self.ders_table = QTableWidget(0, 5)
        self.ders_table.setHorizontalHeaderLabels(["Ders Kodu", "Ders Adı", "Öğretim Elemanı", "Sınıf", "Yapısı"])
        self.ders_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.ders_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.ders_table.itemClicked.connect(self.on_ders_clicked)
        
        table_layout.addWidget(self.ders_table)
        
        layout.addWidget(search_group)
        layout.addWidget(table_group)
        self.load_dersler_to_table()
        self.populate_ders_combobox()

    def create_ogrenci_listesi_tab(self, tab):
        self.ogrenci_dosya_yolu_label, layout = self.create_file_upload_tab(tab, self.select_ogrenci_listesi_file, self.upload_ogrenci_listesi)
        self.ogrenci_bilgi_label = QLabel()
        layout.addWidget(self.ogrenci_bilgi_label)
        
        # Öğrenci arama bölümü
        search_group = QGroupBox("Öğrenci Arama")
        search_layout = QVBoxLayout(search_group)
        
        # Arama formu
        search_form = QWidget()
        search_form_layout = QHBoxLayout(search_form)
        self.ogrenci_arama_input = QLineEdit(placeholderText="Öğrenci numarasını girin...")
        arama_button = QPushButton("Ara")
        arama_button.clicked.connect(self.search_ogrenci)
        search_form_layout.addWidget(QLabel("Öğrenci No:"))
        search_form_layout.addWidget(self.ogrenci_arama_input)
        search_form_layout.addWidget(arama_button)
        
        # Öğrenci bilgileri gösterimi
        self.ogrenci_arama_sonuc_label = QLabel("Öğrenci Bilgileri: -")
        self.ogrenci_arama_sonuc_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
        
        # Öğrencinin aldığı dersler tablosu
        self.ogrenci_dersleri_table = QTableWidget(0, 2)
        self.ogrenci_dersleri_table.setHorizontalHeaderLabels(["Ders Kodu", "Ders Adı"])
        self.ogrenci_dersleri_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.ogrenci_dersleri_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        search_layout.addWidget(search_form)
        search_layout.addWidget(self.ogrenci_arama_sonuc_label)
        search_layout.addWidget(self.ogrenci_dersleri_table)
        
        # Öğrenci listesi tablosu
        table_group = QGroupBox("Mevcut Öğrenciler")
        table_layout = QVBoxLayout(table_group)

        self.ogrenci_table = QTableWidget(0, 3)
        self.ogrenci_table.setHorizontalHeaderLabels(["Öğrenci No", "Ad Soyad", "Sınıf"])
        self.ogrenci_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.ogrenci_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.ogrenci_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        table_layout.addWidget(self.ogrenci_table)
        layout.addWidget(search_group)
        layout.addWidget(table_group)
        
        self.update_ogrenci_sayisi_label()
        self.load_ogrenciler_to_table()


    def _find_column_name(self, df_columns, possible_names):
        for name in possible_names:
            if name in df_columns: return name
        return None

    def upload_ders_listesi(self):
        # Bu fonksiyonun başındaki DEBUG print'ini ve if not self.ders_listesi_path... kısmını silebilirsiniz.
        # Veya debug için kalabilir.

        if not self.ders_listesi_path:
            QMessageBox.warning(self, "Dosya Seçilmedi", "Lütfen bir dosya seçin.")
            return

        data = []
        try:
            workbook = openpyxl.load_workbook(self.ders_listesi_path, data_only=True)
            sheet = workbook.active

            mevcut_sinif = 0
            mevcut_yapi = "Zorunlu"

            for row in sheet.iter_rows(min_row=1, values_only=True):
                cell_values = [str(cell) if cell is not None else "" for cell in row]
                first_cell, second_cell = cell_values[0], cell_values[1]

                # --- ANA DÜZELTME BURADA ---
                # Sınıf başlığını A veya B sütununda ara
                class_header_text = first_cell if "Sınıf" in first_cell else second_cell
                if "Sınıf" in class_header_text:
                    match = re.search(r'\d+', class_header_text)
                    if match:
                        mevcut_sinif = int(match.group(0))
                        mevcut_yapi = "Zorunlu"
                        continue # Başlık satırını atla
                # --- DÜZELTME BİTTİ ---

                if "SEÇMELİ" in first_cell or "SEÇMELİ" in second_cell:
                    mevcut_yapi = "Seçmeli"
                    continue

                if first_cell == "DERS KODU" or not any(row):
                    continue

                if first_cell and mevcut_sinif > 0:
                    ders_kodu = first_cell
                    ders_adi = cell_values[1]
                    ogretim_elemani = cell_values[2]

                    data.append((ders_kodu, ders_adi, ogretim_elemani, mevcut_sinif, mevcut_yapi, self.bolum_id))

        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Excel dosyası işlenirken bir hata oluştu: {e}")
            return

        if not data:
            QMessageBox.warning(self, "Veri Bulunamadı", "Excel dosyasında beklenen formatta hiçbir ders verisi bulunamadı.")
            return

        if QMessageBox.question(self, 'Onay', f"Excel dosyasından {len(data)} ders bulundu. Mevcut dersler silinip bunlar eklenecektir. Onaylıyor musunuz?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            db = DatabaseManager()
            db.delete_dersler_by_bolum(self.bolum_id)
            success = db.add_dersler_bulk(data)
            db.close()
            if success:
                QMessageBox.information(self, "Başarılı", "Ders listesi başarıyla yüklendi.")
                self.load_dersler_to_table()
                self.populate_ders_combobox()
                self.populate_ders_secim_listesi()
            else:
                QMessageBox.critical(self, "Hata", "Dersler veritabanına kaydedilirken bir hata oluştu.")

    def upload_ogrenci_listesi(self):
        if not self.ogrenci_listesi_path: 
            QMessageBox.warning(self, "Dosya Seçilmedi", "Lütfen bir dosya seçin.")
            return
        
        try:
            df = pd.read_excel(self.ogrenci_listesi_path)
            sutun_map = {
                'no': self._find_column_name(df.columns, ['OGRENCI NO', 'Ogrenci No', 'Öğrenci No']), 
                'ad_soyad': self._find_column_name(df.columns, ['AD SOYAD', 'Ad Soyad']), 
                'sinif': self._find_column_name(df.columns, ['SINIF', 'Sınıf']), 
                'ders_kodu': self._find_column_name(df.columns, ['DERS KODU', 'Ders Kodu', 'Ders'])
            }
            
            if not all(sutun_map.values()): 
                QMessageBox.critical(self, "Sütun Hatası", f"Excel'de şu temel sütunlar bulunamadı: {[k for k, v in sutun_map.items() if v is None]}")
                return
            
            db = DatabaseManager()
            ders_id_map = db.get_ders_id_map_by_bolum(self.bolum_id)
            db.close()
            
            ogrenciler, links = set(), []
            for _, r in df.iterrows():
                try: 
                    sinif_int = int(str(r[sutun_map['sinif']]).split('.')[0].strip())
                except: 
                    QMessageBox.critical(self, "Veri Hatası", f"'{r[sutun_map['sinif']]}' geçerli bir sınıf numarası değil.")
                    return
                
                ogrenciler.add((str(r[sutun_map['no']]), r[sutun_map['ad_soyad']], sinif_int, self.bolum_id))
                ders_kodu = r[sutun_map['ders_kodu']]
                
                if ders_kodu in ders_id_map: 
                    links.append((str(r[sutun_map['no']]), ders_id_map[ders_kodu]))
                else: 
                    QMessageBox.warning(self, "Hata", f"'{ders_kodu}' kodlu ders sistemde yok.")
                    return
                    
        except Exception as e: 
            QMessageBox.critical(self, "Hata", f"Dosya okunamadı veya işlenemedi: {e}")
            return
        
        # Update mantığı için onay mesajı
        if QMessageBox.question(self, 'Onay', 
                               f"Excel dosyasından {len(ogrenciler)} öğrenci ve {len(links)} ders kaydı bulundu.\n\n"
                               f"Mevcut öğrenci bilgileri güncellenecek, yeni öğrenciler eklenecektir.\n"
                               f"Mevcut öğrenci-ders ilişkileri korunacak, yeni ilişkiler eklenecektir.\n\n"
                               f"Devam etmek istiyor musunuz?", 
                               QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            
            db = DatabaseManager()
            # Update mantığı: mevcut verileri silmek yerine güncelle/ekle
            success1 = db.update_or_insert_ogrenciler_bulk(list(ogrenciler))
            success2 = db.update_or_insert_ogrenci_ders_links_bulk(links)
            db.close()
            
            if success1 and success2:
                QMessageBox.information(self, "Başarılı", 
                                      f"Öğrenci listesi başarıyla güncellendi.\n"
                                      f"• {len(ogrenciler)} öğrenci işlendi\n"
                                      f"• {len(links)} ders kaydı işlendi")
                self.load_ogrenciler_to_table()
                self.update_ogrenci_sayisi_label()
                self.populate_ders_secim_listesi()
            else:
                QMessageBox.critical(self, "Hata", "Öğrenci verileri güncellenemedi.")

    # ... Diğer tüm yardımcı fonksiyonlar (add_derslik, delete_derslik, load_derslikler vb.) buraya gelecek ...
    # Aşağıya tam ve eksiksiz olarak eklenmiştir.

    def add_derslik(self):
        data = [i.text() for i in self.derslik_inputs.values()]
        if not all(data): QMessageBox.warning(self, "Eksik Bilgi", "Lütfen tüm alanları doldurun."); return
        db = DatabaseManager(); success = db.add_derslik((*data, self.bolum_id)); db.close()
        if success: QMessageBox.information(self, "Başarılı", "Derslik eklendi."); self.load_derslikler(); [i.clear() for i in self.derslik_inputs.values()]
        else: QMessageBox.critical(self, "Hata", "Derslik eklenemedi.")

    def delete_derslik(self):
        if self.derslik_table.currentRow() < 0: QMessageBox.warning(self, "Seçim Yapılmadı", "Silmek için bir derslik seçin."); return
        derslik_id = int(self.derslik_table.item(self.derslik_table.currentRow(), 0).text())
        if QMessageBox.question(self, 'Onay', f"ID: {derslik_id} olan dersliği silmek istediğinizden emin misiniz?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            db = DatabaseManager(); success = db.delete_derslik(derslik_id); db.close()
            if success: QMessageBox.information(self, "Başarılı", "Derslik silindi."); self.load_derslikler()
            else: QMessageBox.critical(self, "Hata", "Derslik silinemedi.")

    def load_derslikler(self):
        db = DatabaseManager(); derslikler = db.get_derslikler_by_bolum(self.bolum_id); db.close()
        self.derslik_table.setRowCount(len(derslikler)); [self.derslik_table.setItem(r, c, QTableWidgetItem(str(d))) for r, row in enumerate(derslikler) for c, d in enumerate(row)]

    def select_file(self, label_widget):
        file_name, _ = QFileDialog.getOpenFileName(self, "Excel Dosyası Seç", "", "Excel Dosyaları (*.xlsx *.xls)")
        if file_name: label_widget.setText(file_name)
        return file_name

    def select_ders_listesi_file(self): self.ders_listesi_path = self.select_file(self.ders_dosya_yolu_label)
    def select_ogrenci_listesi_file(self): self.ogrenci_listesi_path = self.select_file(self.ogrenci_dosya_yolu_label)

    def load_dersler_to_table(self):
        db = DatabaseManager(); dersler = db.get_dersler_by_bolum(self.bolum_id); db.close()
        self.ders_table.setRowCount(len(dersler)); [self.ders_table.setItem(r, c, QTableWidgetItem(str(d))) for r, row in enumerate(dersler) for c, d in enumerate(row)]

    def update_ogrenci_sayisi_label(self):
        db = DatabaseManager(); count = db.get_ogrenci_sayisi_by_bolum(self.bolum_id); db.close()
        self.ogrenci_bilgi_label.setText(f"Sisteme Kayıtlı Toplam Öğrenci Sayısı: {count}")

    def populate_ders_combobox(self):
        """Ders combobox'ını doldurur."""
        db = DatabaseManager()
        dersler = db.get_all_dersler_by_bolum(self.bolum_id)
        db.close()
        
        self.ders_secim_combobox.clear()
        self.ders_secim_combobox.addItem("Ders seçin...", -1)
        
        for ders_id, ders_kodu, ders_adi in dersler:
            self.ders_secim_combobox.addItem(f"{ders_kodu} - {ders_adi}", ders_id)

    def populate_ders_secim_listesi(self):
        self.ders_secim_listesi.clear()
        db = DatabaseManager(); dersler = db.get_ders_ve_ogrenci_sayilari(self.bolum_id); db.close()
        for ders_id, ders_kodu, ders_adi, sinif, ogrenci_sayisi in dersler:
            item_text = f"[{ders_kodu}] {ders_adi} ({sinif}. Sınıf) - {ogrenci_sayisi} Öğrenci"
            list_item = QListWidgetItem(item_text)
            list_item.setFlags(list_item.flags() | Qt.ItemFlag.ItemIsUserCheckable); list_item.setCheckState(Qt.CheckState.Checked)
            list_item.setData(Qt.ItemDataRole.UserRole, (ders_id, ogrenci_sayisi))
            self.ders_secim_listesi.addItem(list_item)

    def generate_schedule(self):
        # Sınav programını oluştur
        # Kısıtları topla
        constraints = {
            'baslangic_tarihi': self.baslangic_tarihi.date().toPyDate(),
            'bitis_tarihi': self.bitis_tarihi.date().toPyDate(),
            'cumartesi_haric': self.cumartesi_check.isChecked(),
            'pazar_haric': self.pazar_check.isChecked(),
            'sinav_suresi': self.varsayilan_sure.value(),
            'bekleme_suresi': self.varsayilan_bekleme.value(),
            'ayni_zamanda_sinav_yok': self.ayni_zamanda_sinav_yok_check.isChecked()
        }
        
        # Seçili dersleri topla
        secili_dersler, secili_ders_idler = [], []
        for i in range(self.ders_secim_listesi.count()):
            item = self.ders_secim_listesi.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                ders_id, ogrenci_sayisi = item.data(Qt.ItemDataRole.UserRole)
                ders_text = item.text()
                ders_kodu = ders_text.split(']')[0][1:]
                ders_adi = ders_text.split('] ')[1].split(' (')[0]
                
                # İstisna süre kontrolü
                istisna_sure = self.get_exception_time(ders_id)
                sinav_suresi = istisna_sure if istisna_sure else constraints['sinav_suresi']
                
                secili_dersler.append({
                    'id': ders_id,
                    'kod': ders_kodu,
                    'ad': ders_adi,
                    'ogrenci_sayisi': ogrenci_sayisi,
                    'sinav_suresi': sinav_suresi
                })
                secili_ders_idler.append(ders_id)
        
        if not secili_dersler:
            QMessageBox.warning(self, "Hata", "Hiç ders seçmediniz. En az bir ders seçmelisiniz.")
            return

        # Veritabanından verileri al
        db = DatabaseManager()
        derslik_data = db.get_all_derslikler_by_bolum(self.bolum_id)
        derslikler = [{'id': d[0], 'ad': d[1], 'kapasite': d[2], 'enine_sira': d[3], 'boyuna_sira': d[4]} for d in derslik_data]
        ders_ogrencileri = db.get_ogrenciler_by_ders_ids(secili_ders_idler)
        db.close()
        
        if not derslikler:
            QMessageBox.critical(self, "Hata", "Hiç derslik yok! Önce derslik eklemelisiniz.")
            return

        # Scheduler'ı çalıştır
        scheduler = Scheduler(secili_dersler, derslikler, ders_ogrencileri, constraints)
        results, atanamayanlar = scheduler.create_schedule()

        # Sonuçları tabloya yükle
        self.sonuc_table.setRowCount(len(results))
        for row, result in enumerate(results):
            for col, key in enumerate(["tarih", "saat", "kod", "ad", "derslikler", "ogrenci_sayisi"]):
                self.sonuc_table.setItem(row, col, QTableWidgetItem(str(result.get(key, ''))))

        # Başarı mesajı
        success_msg = f"✅ {len(results)} sınav başarıyla atandı!"
        if atanamayanlar:
            success_msg += f"\n\n⚠️ Atanamayan dersler:\n" + "\n".join(atanamayanlar)
        
        QMessageBox.information(self, "İşlem Tamamlandı", success_msg)
        
        # Oturma planı butonunu aktif et
        self.oturma_plani_button.setEnabled(True)

    def search_student(self):
        ogrenci_no = self.ogrenci_no_input.text().strip()
        if not ogrenci_no: QMessageBox.warning(self, "Eksik Bilgi", "Bir öğrenci numarası girin."); return
        db = DatabaseManager(); results = db.get_student_info_by_no(ogrenci_no); db.close()
        self.ogrenci_dersleri_table.setRowCount(0)
        if not results: self.ogrenci_adi_label.setText(f"Öğrenci bulunamadı."); QMessageBox.information(self, "Bulunamadı", f"'{ogrenci_no}' numaralı öğrenci yok."); return
        self.ogrenci_adi_label.setText(f"Aranan Öğrenci: {results[0][0]}")
        self.ogrenci_dersleri_table.setRowCount(len(results)); [self.ogrenci_dersleri_table.setItem(r, c, QTableWidgetItem(d)) for r, data in enumerate(results) for c, d in enumerate(data[1:])]

    def list_students_for_course(self, index):
        ders_id = self.ders_secim_combobox.itemData(index)
        self.dersteki_ogrenciler_table.setRowCount(0)
        if not ders_id or ders_id == -1: return
        db = DatabaseManager(); results = db.get_students_by_ders_id(ders_id); db.close()
        self.dersteki_ogrenciler_table.setRowCount(len(results)); [self.dersteki_ogrenciler_table.setItem(r, c, QTableWidgetItem(d)) for r, data in enumerate(results) for c, d in enumerate(data)]

    def export_to_excel(self):
        """Gelişmiş Excel çıktısı oluşturur"""
        if self.sonuc_table.rowCount() == 0:
            QMessageBox.warning(self, "Veri Yok", "Dışa aktarılacak program bulunmuyor.")
            return
        
        from PyQt6.QtWidgets import QFileDialog
        file_name, _ = QFileDialog.getSaveFileName(
            self, "Excel Olarak Kaydet", "sinav_programi.xlsx", "Excel Dosyaları (*.xlsx)"
        )
        
        if not file_name:
            return
        
        try:
            # Excel dosyası oluştur
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
            
            wb = Workbook()
            ws = wb.active
            ws.title = "Sınav Programı"
            
            # Başlık stilleri
            title_font = Font(name='Arial', size=16, bold=True, color='FFFFFF')
            header_font = Font(name='Arial', size=12, bold=True, color='FFFFFF')
            data_font = Font(name='Arial', size=11)
            
            title_fill = PatternFill(start_color='2E86AB', end_color='2E86AB', fill_type='solid')
            header_fill = PatternFill(start_color='A23B72', end_color='A23B72', fill_type='solid')
            
            # Başlık
            ws.merge_cells('A1:F1')
            ws['A1'] = f"BİLGİSAYAR MÜHENDİSLİĞİ BÖLÜMÜ {self.sinav_turu_combobox.currentText().upper()} SINAV PROGRAMI"
            ws['A1'].font = title_font
            ws['A1'].fill = title_fill
            ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
            
            # Tarih bilgisi
            ws.merge_cells('A2:F2')
            ws['A2'] = f"Oluşturma Tarihi: {QDate.currentDate().toString('dd.MM.yyyy')}"
            ws['A2'].font = Font(name='Arial', size=10, italic=True)
            ws['A2'].alignment = Alignment(horizontal='center')
            
            # Boş satır
            ws['A3'] = ""
            
            # Tablo başlıkları
            headers = ["Tarih", "Sınav Saati", "Ders Adı", "Öğretim Elemanı", "Derslik(ler)", "Öğrenci Sayısı"]
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=4, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Veri satırları
            for row in range(self.sonuc_table.rowCount()):
                excel_row = row + 5
                for col in range(self.sonuc_table.columnCount()):
                    cell_value = self.sonuc_table.item(row, col).text()
                    cell = ws.cell(row=excel_row, column=col + 1, value=cell_value)
                    cell.font = data_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                    
                    # Çift satırları farklı renkle boya
                    if row % 2 == 0:
                        cell.fill = PatternFill(start_color='F8F9FA', end_color='F8F9FA', fill_type='solid')
            
            # Sütun genişliklerini ayarla
            column_widths = [12, 12, 30, 20, 20, 15]
            for col, width in enumerate(column_widths, 1):
                ws.column_dimensions[get_column_letter(col)].width = width
            
            # Kenarlık ekle
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            for row in range(4, 4 + self.sonuc_table.rowCount() + 1):
                for col in range(1, len(headers) + 1):
                    ws.cell(row=row, column=col).border = thin_border
            
            # Dosyayı kaydet
            wb.save(file_name)
            
            QMessageBox.information(
                self, "Başarılı", 
                f"📊 Excel dosyası başarıyla oluşturuldu!\n\n"
                f"📁 Dosya Konumu: {file_name}\n"
                f"📋 Toplam Sınav Sayısı: {self.sonuc_table.rowCount()}"
            )
            
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Excel oluşturulurken hata oluştu:\n{str(e)}")

    def open_seating_plan(self, item):
        row = item.row()
        sinav_bilgisi = {k: self.sonuc_table.item(row, i).text() for i, k in enumerate(["tarih", "saat", "kod", "ad", "derslikler"])}
        db = DatabaseManager()
        ders_id_map = {v: k for k, v in db.get_ders_id_map_by_bolum(self.bolum_id).items()}; ders_id = ders_id_map.get(sinav_bilgisi['kod'])
        if not ders_id: QMessageBox.critical(self, "Hata", "Ders ID'si bulunamadı."); db.close(); return
        ogrenci_listesi = db.get_ogrenci_listesi_by_ders_id(ders_id); db.close()
        self.seating_plan_window = SeatingPlanWindow(sinav_bilgisi, ogrenci_listesi, self.bolum_id)
        self.seating_plan_window.show()

    def load_ogrenciler_to_table(self):
        """Öğrenci listesini tabloya yükler."""
        db = DatabaseManager()
        ogrenciler = db.get_all_ogrenciler_by_bolum(self.bolum_id)
        db.close()
        
        # Güvenlik kontrolü: ogrenciler None olabilir
        if ogrenciler is None:
            ogrenciler = []
        
        self.ogrenci_table.setRowCount(len(ogrenciler))
        for r, row in enumerate(ogrenciler):
            for c, d in enumerate(row):
                self.ogrenci_table.setItem(r, c, QTableWidgetItem(str(d)))

    def search_derslik(self):
        """Derslik kodu veya ID'sine göre arama yapar."""
        search_term = self.derslik_arama_input.text().strip()
        if not search_term:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen bir derslik kodu veya ID girin.")
            return
        
        db = DatabaseManager()
        derslik = None
        
        # Önce derslik kodu olarak ara (daha yaygın kullanım)
        derslik = db.get_derslik_by_kodu(search_term, self.bolum_id)
        
        # Derslik kodu olarak bulunamazsa, ID olarak ara
        if not derslik:
            try:
                derslik_id = int(search_term)
                derslik = db.get_derslik_by_id_and_bolum(derslik_id, self.bolum_id)
            except ValueError:
                # Sayısal değilse zaten derslik kodu araması yapıldı
                pass
        
        db.close()
        
        if derslik:
            derslik_id, derslik_kodu, derslik_adi, kapasite, enine_sira, boyuna_sira, sira_yapisi = derslik
            self.derslik_bilgi_label.setText(
                f"Derslik Bilgileri: {derslik_adi} ({derslik_kodu}) - "
                f"Kapasite: {kapasite}, Sıra: {enine_sira}x{boyuna_sira}, Yapı: {sira_yapisi}"
            )
            self.gorsellestir_button.setEnabled(True)
            self.selected_derslik_id = derslik_id
        else:
            self.derslik_bilgi_label.setText("Derslik Bilgileri: Derslik bulunamadı")
            self.gorsellestir_button.setEnabled(False)
            QMessageBox.warning(self, "Bulunamadı", f"'{search_term}' kodu/ID'si olan derslik bulunamadı.")

    def on_derslik_double_click(self, item):
        """Derslik tablosunda çift tıklama ile arama yapar."""
        row = item.row()
        derslik_kodu = self.derslik_table.item(row, 1).text()  # Derslik kodu sütunu
        self.derslik_arama_input.setText(derslik_kodu)
        self.search_derslik()

    def edit_derslik(self):
        """Seçili dersliği düzenler."""
        if self.derslik_table.currentRow() < 0:
            QMessageBox.warning(self, "Seçim Yapılmadı", "Düzenlemek için bir derslik seçin.")
            return
        
        row = self.derslik_table.currentRow()
        derslik_id = int(self.derslik_table.item(row, 0).text())
        
        # Mevcut bilgileri al
        db = DatabaseManager()
        derslik = db.get_derslik_by_id(derslik_id)
        db.close()
        
        if not derslik:
            QMessageBox.critical(self, "Hata", "Derslik bilgileri alınamadı.")
            return
        
        # Düzenleme dialogu oluştur
        from PyQt6.QtWidgets import QDialog, QDialogButtonBox
        dialog = QDialog(self)
        dialog.setWindowTitle("Derslik Düzenle")
        dialog.setModal(True)
        dialog.resize(400, 300)
        
        layout = QFormLayout(dialog)
        
        # Input alanları
        inputs = {}
        fields = ["Kodu", "Adı", "Kapasite", "Enine Sıra", "Boyuna Sıra", "Sıra Yapısı"]
        values = [derslik[1], derslik[2], str(derslik[3]), str(derslik[4]), str(derslik[5]), str(derslik[6])]
        
        for field, value in zip(fields, values):
            inputs[field] = QLineEdit(value)
            layout.addRow(f"Derslik {field}:", inputs[field])
        
        # Butonlar
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # Yeni değerleri al
            new_values = [inputs[field].text().strip() for field in fields]
            
            if not all(new_values):
                QMessageBox.warning(self, "Eksik Bilgi", "Tüm alanları doldurun.")
                return
            
            try:
                # Sayısal değerleri kontrol et
                kapasite = int(new_values[2])
                enine_sira = int(new_values[3])
                boyuna_sira = int(new_values[4])
                sira_yapisi = int(new_values[5])
            except ValueError:
                QMessageBox.warning(self, "Geçersiz Veri", "Kapasite ve sıra bilgileri sayı olmalıdır.")
                return
            
            # Veritabanını güncelle
            db = DatabaseManager()
            success = db.update_derslik(derslik_id, new_values[0], new_values[1], kapasite, enine_sira, boyuna_sira, sira_yapisi)
            db.close()
            
            if success:
                QMessageBox.information(self, "Başarılı", "Derslik başarıyla güncellendi.")
                self.load_derslikler()
            else:
                QMessageBox.critical(self, "Hata", "Derslik güncellenemedi.")

    def show_derslik_visualization(self):
        """Derslik görselleştirmesini gösterir."""
        if not hasattr(self, 'selected_derslik_id') or not self.selected_derslik_id:
            QMessageBox.warning(self, "Derslik Seçilmedi", "Önce bir derslik arayın.")
            return
        
        db = DatabaseManager()
        derslik = db.get_derslik_by_id(self.selected_derslik_id)
        db.close()
        
        if not derslik:
            QMessageBox.critical(self, "Hata", "Derslik bilgileri alınamadı.")
            return
        
        derslik_id, derslik_kodu, derslik_adi, kapasite, enine_sira, boyuna_sira, sira_yapisi = derslik
        
        # Görselleştirme penceresi oluştur
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QScrollArea, QWidget, QHBoxLayout
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QPainter, QPen, QBrush, QColor
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Derslik Görselleştirmesi - {derslik_adi}")
        dialog.setModal(True)
        dialog.resize(800, 600)
        
        layout = QVBoxLayout(dialog)
        
        # Bilgi etiketi
        info_label = QLabel(f"Derslik: {derslik_adi} ({derslik_kodu}) - Kapasite: {kapasite} - Sıra: {enine_sira}x{boyuna_sira}")
        info_label.setStyleSheet("font-weight: bold; font-size: 14px; padding: 10px;")
        layout.addWidget(info_label)
        
        # Görselleştirme alanı
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        # Derslik görselleştirme widget'ı
        class DerslikVisualizationWidget(QWidget):
            def __init__(self, enine_sira, boyuna_sira, sira_yapisi):
                super().__init__()
                self.enine_sira = enine_sira
                self.boyuna_sira = boyuna_sira
                self.sira_yapisi = sira_yapisi
                self.setMinimumSize(600, 400)
            
            def paintEvent(self, event):
                painter = QPainter(self)
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                
                # Arka plan
                painter.fillRect(self.rect(), QColor(240, 240, 240))
                
                # Derslik sınırları
                margin = 50
                width = self.width() - 2 * margin
                height = self.height() - 2 * margin
                
                painter.setPen(QPen(QColor(0, 0, 0), 2))
                painter.drawRect(margin, margin, width, height)
                
                # Sıra çizgileri
                painter.setPen(QPen(QColor(100, 100, 100), 1))
                
                # Dikey çizgiler (sütunlar)
                for i in range(1, self.boyuna_sira):
                    x = margin + (i * width // self.boyuna_sira)
                    painter.drawLine(x, margin, x, margin + height)
                
                # Yatay çizgiler (sıralar)
                for i in range(1, self.enine_sira):
                    y = margin + (i * height // self.enine_sira)
                    painter.drawLine(margin, y, margin + width, y)
                
                # Sıra numaraları
                painter.setPen(QPen(QColor(0, 0, 0), 1))
                painter.setFont(painter.font())
                
                for i in range(self.enine_sira):
                    for j in range(self.boyuna_sira):
                        x = margin + (j * width // self.boyuna_sira) + (width // self.boyuna_sira) // 2
                        y = margin + (i * height // self.enine_sira) + (height // self.enine_sira) // 2
                        painter.drawText(x - 10, y + 5, f"{i+1},{j+1}")
        
        viz_widget = DerslikVisualizationWidget(enine_sira, boyuna_sira, sira_yapisi)
        scroll_area.setWidget(viz_widget)
        layout.addWidget(scroll_area)
        
        dialog.exec()

    def search_ogrenci(self):
        """Öğrenci numarasına göre arama yapar ve aldığı dersleri gösterir."""
        ogrenci_no = self.ogrenci_arama_input.text().strip()
        if not ogrenci_no:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen bir öğrenci numarası girin.")
            return
        
        db = DatabaseManager()
        
        # Öğrenci bilgilerini al
        ogrenci = db.get_ogrenci_by_no(ogrenci_no, self.bolum_id)
        if not ogrenci:
            self.ogrenci_arama_sonuc_label.setText("Öğrenci Bilgileri: Öğrenci bulunamadı")
            self.ogrenci_dersleri_table.setRowCount(0)
            db.close()
            QMessageBox.warning(self, "Bulunamadı", f"'{ogrenci_no}' numaralı öğrenci bulunamadı.")
            return
        
        ogrenci_no, ad_soyad, sinif = ogrenci
        self.ogrenci_arama_sonuc_label.setText(f"Öğrenci: {ad_soyad}")
        
        # Öğrencinin aldığı dersleri al
        dersler = db.get_ogrenci_dersleri(ogrenci_no, self.bolum_id)
        
        # Dersler tablosunu doldur
        self.ogrenci_dersleri_table.setRowCount(len(dersler))
        for r, (ders_kodu, ders_adi) in enumerate(dersler):
            self.ogrenci_dersleri_table.setItem(r, 0, QTableWidgetItem(ders_kodu))
            self.ogrenci_dersleri_table.setItem(r, 1, QTableWidgetItem(ders_adi))
        
        db.close()

    def list_ogrenciler_for_ders(self):
        """Seçili dersi alan öğrencileri listeler."""
        ders_id = self.ders_secim_combobox.currentData()
        if ders_id == -1:
            self.dersteki_ogrenciler_table.setRowCount(0)
            return
        
        db = DatabaseManager()
        ogrenciler = db.get_ders_ogrencileri(ders_id, self.bolum_id)
        
        # Öğrenciler tablosunu doldur
        self.dersteki_ogrenciler_table.setRowCount(len(ogrenciler))
        for r, (ogrenci_no, ad_soyad) in enumerate(ogrenciler):
            self.dersteki_ogrenciler_table.setItem(r, 0, QTableWidgetItem(ogrenci_no))
            self.dersteki_ogrenciler_table.setItem(r, 1, QTableWidgetItem(ad_soyad))
        
        db.close()

    def on_ders_clicked(self, item):
        """Ders tablosunda ders seçildiğinde combobox'ı günceller."""
        row = item.row()
        ders_kodu = self.ders_table.item(row, 0).text()
        
        # Combobox'ta bu dersi bul ve seç
        for i in range(self.ders_secim_combobox.count()):
            if self.ders_secim_combobox.itemText(i).startswith(ders_kodu):
                self.ders_secim_combobox.setCurrentIndex(i)
                break

    def select_all_courses(self):
        # Tüm dersleri seç
        for i in range(self.ders_secim_listesi.count()):
            item = self.ders_secim_listesi.item(i)
            item.setCheckState(Qt.CheckState.Checked)

    def deselect_all_courses(self):
        # Tüm derslerin seçimini kaldır
        for i in range(self.ders_secim_listesi.count()):
            item = self.ders_secim_listesi.item(i)
            item.setCheckState(Qt.CheckState.Unchecked)

    def populate_istisna_ders_combobox(self):
        """İstisna ders combobox'ını doldurur"""
        db = DatabaseManager()
        dersler = db.get_all_dersler_by_bolum(self.bolum_id)
        db.close()
        
        self.istisna_ders_combobox.clear()
        self.istisna_ders_combobox.addItem("Ders seçin...", -1)
        
        for ders_id, ders_kodu, ders_adi in dersler:
            self.istisna_ders_combobox.addItem(f"{ders_kodu} - {ders_adi}", ders_id)

    def add_exception_time(self):
        """İstisna süre ekler"""
        ders_id = self.istisna_ders_combobox.currentData()
        if ders_id == -1:
            QMessageBox.warning(self, "Ders Seçilmedi", "Lütfen bir ders seçin.")
            return
        
        sure = self.istisna_sure_spinbox.value()
        ders_text = self.istisna_ders_combobox.currentText()
        
        # İstisna listesine ekle
        item_text = f"{ders_text} - {sure} dk"
        list_item = QListWidgetItem(item_text)
        list_item.setData(Qt.ItemDataRole.UserRole, (ders_id, sure))
        self.istisna_listesi.addItem(list_item)
        
        # Combobox'ı temizle
        self.istisna_ders_combobox.setCurrentIndex(0)

    def get_exception_time(self, ders_id):
        """Belirli bir ders için istisna süre döndürür"""
        for i in range(self.istisna_listesi.count()):
            item = self.istisna_listesi.item(i)
            item_ders_id, sure = item.data(Qt.ItemDataRole.UserRole)
            if item_ders_id == ders_id:
                return sure
        return None

    def show_seating_plans(self):
        """Oturma planları penceresini açar"""
        if self.sonuc_table.rowCount() == 0:
            QMessageBox.warning(self, "Veri Yok", "Önce sınav programı oluşturun.")
            return
        
        # Oturma planları penceresini oluştur
        from gui.seating_plans_window import SeatingPlansWindow
        self.seating_plans_window = SeatingPlansWindow(self.sonuc_table, self.bolum_id)
        self.seating_plans_window.show()

    def logout(self):
        """Çıkış yapar ve login penceresine döner."""
        reply = QMessageBox.question(self, 'Çıkış Onayı', 
                                   'Çıkış yapmak istediğinizden emin misiniz?',
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                   QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            # Login penceresini import et ve göster
            from gui.login_window import LoginWindow
            self.login_window = LoginWindow()
            self.login_window.show()
            self.close()