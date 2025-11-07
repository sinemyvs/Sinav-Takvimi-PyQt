# gui/admin_main_window.py

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QPushButton, QLineEdit, QFormLayout,
    QMessageBox, QHeaderView, QGroupBox, QComboBox, QTabWidget,
    QLabel, QFileDialog, QListWidget, QListWidgetItem, QCheckBox,
    QDateEdit, QSpinBox
)
from PyQt6.QtCore import Qt, QDate
from database.database_manager import DatabaseManager
import openpyxl
import pandas as pd
import re
from logic.scheduler import Scheduler
from gui.seating_plan_window import SeatingPlanWindow


class AdminMainWindow(QMainWindow):
    """Admin'in tüm bölümleri yönettiği ana panel."""

    def __init__(self):
        super().__init__()
        self.bolumler_map = {}  # Bölüm adlarını ID'lere eşleştirmek için
        self.selected_bolum_id = None  # Seçili bölüm ID'si
        self.ders_listesi_path = ""
        self.ogrenci_listesi_path = ""
        self.seating_plan_window = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle("Admin Paneli - Tüm Bölüm Yönetimi")
        self.setMinimumSize(1200, 800)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Bölüm seçimi ve çıkış butonu
        bolum_layout = QHBoxLayout()
        bolum_layout.addWidget(QLabel("Çalışılacak Bölüm:"))
        self.bolum_secim_combobox = QComboBox()
        self.bolum_secim_combobox.currentTextChanged.connect(self.on_bolum_changed)
        bolum_layout.addWidget(self.bolum_secim_combobox)
        bolum_layout.addStretch()

        # Çıkış butonu
        self.cikis_button = QPushButton("Çıkış")
        self.cikis_button.setStyleSheet(
            "QPushButton { background-color: #dc3545; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #c82333; }")
        self.cikis_button.clicked.connect(self.logout)
        bolum_layout.addWidget(self.cikis_button)

        layout.addLayout(bolum_layout)

        # Tab widget
        self.tab_widget = QTabWidget()

        # Kullanıcı Yönetimi Tab
        self.create_user_management_tab()

        # Derslik Yönetimi Tab
        self.create_derslik_management_tab()

        # Ders Listesi Tab
        self.create_ders_listesi_tab()

        # Öğrenci Listesi Tab
        self.create_ogrenci_listesi_tab()

        # Sınav Planlama Tab (YENİ VE GELİŞMİŞ HALİ)
        self.create_sinav_planlama_tab()

        layout.addWidget(self.tab_widget)
        self.populate_bolum_combobox()
        self.load_users_to_table()

        # İlk bölümü otomatik seç (Bilgisayar Müh. varsa onu seç)
        if self.bolum_secim_combobox.count() > 0:
            bilgisayar_index = self.bolum_secim_combobox.findText("Bilgisayar Mühendisliği", Qt.MatchFlag.MatchContains)
            self.bolum_secim_combobox.setCurrentIndex(bilgisayar_index if bilgisayar_index != -1 else 0)
            self.on_bolum_changed(self.bolum_secim_combobox.currentText())

    def create_user_management_tab(self):
        """Kullanıcı yönetimi tab'ını oluşturur."""
        tab = QWidget()
        layout = QHBoxLayout(tab)

        # Sol taraf: Kullanıcı ekleme formu
        form_group = QGroupBox("Yeni Kullanıcı Ekle")
        form_layout = QFormLayout(form_group)

        self.eposta_input = QLineEdit()
        self.sifre_input = QLineEdit()
        self.sifre_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.rol_combobox = QComboBox()
        self.rol_combobox.addItems(["Bölüm Koordinatörü", "Admin"])
        self.bolum_combobox = QComboBox()

        self.rol_combobox.currentTextChanged.connect(self.toggle_bolum_combobox)

        form_layout.addRow("E-posta:", self.eposta_input)
        form_layout.addRow("Şifre:", self.sifre_input)
        form_layout.addRow("Rol:", self.rol_combobox)
        form_layout.addRow("Bölüm (Koordinatör ise):", self.bolum_combobox)

        self.ekle_button = QPushButton("Kullanıcı Ekle")
        self.ekle_button.clicked.connect(self.add_user)
        form_layout.addWidget(self.ekle_button)

        # Sağ taraf: Kullanıcı listesi
        table_group = QGroupBox("Mevcut Kullanıcılar")
        table_layout = QVBoxLayout(table_group)

        self.user_table = QTableWidget(0, 4)
        self.user_table.setHorizontalHeaderLabels(["ID", "E-posta", "Rol", "Atandığı Bölüm"])
        self.user_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.user_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.user_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.sil_button = QPushButton("Seçili Kullanıcıyı Sil")
        self.sil_button.clicked.connect(self.delete_user)

        table_layout.addWidget(self.user_table)
        table_layout.addWidget(self.sil_button)

        layout.addWidget(form_group, 1)
        layout.addWidget(table_group, 2)

        self.tab_widget.addTab(tab, "Kullanıcı Yönetimi")

    def create_derslik_management_tab(self):
        """Derslik yönetimi tab'ını oluşturur."""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # Üst kısım: Derslik ekleme formu
        form_group = QGroupBox("Derslik Ekleme")
        form_layout = QFormLayout(form_group)
        self.derslik_inputs = {f: QLineEdit() for f in
                               ["Kodu", "Adı", "Kapasite", "Enine Sıra", "Boyuna Sıra", "Sıra Yapısı"]}
        for label, widget in self.derslik_inputs.items():
            form_layout.addRow(f"Derslik {label}:", widget)
        ekle_button = QPushButton("Derslik Ekle")
        ekle_button.clicked.connect(self.add_derslik)
        form_layout.addWidget(ekle_button)

        # Orta kısım: Derslik arama ve düzenleme
        search_group = QGroupBox("Derslik Arama ve Düzenleme")
        search_layout = QVBoxLayout(search_group)

        search_form_layout = QHBoxLayout()
        self.derslik_arama_input = QLineEdit(placeholderText="Derslik kodu veya ID girin...")
        arama_button = QPushButton("Ara");
        arama_button.clicked.connect(self.search_derslik)
        search_form_layout.addWidget(QLabel("Derslik Kodu/ID:"));
        search_form_layout.addWidget(self.derslik_arama_input);
        search_form_layout.addWidget(arama_button)

        self.derslik_bilgi_label = QLabel("Derslik Bilgileri: -")
        self.derslik_bilgi_label.setStyleSheet("font-weight: bold; color: #2c3e50;")

        self.gorsellestir_button = QPushButton("Derslik Görselleştir")
        self.gorsellestir_button.setStyleSheet(
            "QPushButton { background-color: #3498db; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #2980b9; }")
        self.gorsellestir_button.clicked.connect(self.show_derslik_visualization)
        self.gorsellestir_button.setEnabled(False)

        search_layout.addLayout(search_form_layout);
        search_layout.addWidget(self.derslik_bilgi_label);
        search_layout.addWidget(self.gorsellestir_button)

        # Alt kısım: Derslik listesi
        table_group = QGroupBox("Mevcut Derslikler")
        table_layout = QVBoxLayout(table_group)

        self.derslik_table = QTableWidget(0, 7)
        self.derslik_table.setHorizontalHeaderLabels(
            ["ID", "Derslik Kodu", "Derslik Adı", "Kapasite", "Enine Sıra", "Boyuna Sıra", "Sıra Yapısı"])
        self.derslik_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.derslik_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.derslik_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.derslik_table.itemDoubleClicked.connect(self.on_derslik_double_click)

        button_layout = QHBoxLayout()
        sil_button = QPushButton("Seçili Dersliği Sil")
        sil_button.setStyleSheet(
            "QPushButton { background-color: #e74c3c; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #c0392b; }")
        sil_button.clicked.connect(self.delete_derslik)

        duzenle_button = QPushButton("Seçili Dersliği Düzenle")
        duzenle_button.setStyleSheet(
            "QPushButton { background-color: #f39c12; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #e67e22; }")
        duzenle_button.clicked.connect(self.edit_derslik)

        button_layout.addWidget(duzenle_button);
        button_layout.addWidget(sil_button);
        button_layout.addStretch()

        table_layout.addWidget(self.derslik_table);
        table_layout.addLayout(button_layout)

        layout.addWidget(form_group);
        layout.addWidget(search_group);
        layout.addWidget(table_group)

        self.tab_widget.addTab(tab, "Derslik Yönetimi")

    def create_ders_listesi_tab(self):
        """Ders listesi yükleme tab'ını oluşturur."""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        file_group = QGroupBox("Ders Listesi Yükleme")
        file_layout = QVBoxLayout(file_group)

        self.ders_dosya_yolu_label = QLabel("Dosya seçilmedi")
        self.ders_dosya_sec_button = QPushButton("Excel Dosyası Seç");
        self.ders_dosya_sec_button.clicked.connect(self.select_ders_listesi_file)
        self.ders_yukle_button = QPushButton("Ders Listesini Yükle");
        self.ders_yukle_button.clicked.connect(self.upload_ders_listesi)

        file_layout.addWidget(self.ders_dosya_yolu_label);
        file_layout.addWidget(self.ders_dosya_sec_button);
        file_layout.addWidget(self.ders_yukle_button)

        search_group = QGroupBox("Ders Arama")
        search_layout = QVBoxLayout(search_group)

        ders_secim_layout = QHBoxLayout()
        ders_secim_layout.addWidget(QLabel("Ders Seçin:"))
        self.ders_secim_combobox = QComboBox()
        self.ders_secim_combobox.currentIndexChanged.connect(self.list_ogrenciler_for_ders)
        ders_secim_layout.addWidget(self.ders_secim_combobox);
        ders_secim_layout.addStretch()

        self.dersteki_ogrenciler_table = QTableWidget(0, 2)
        self.dersteki_ogrenciler_table.setHorizontalHeaderLabels(["Öğrenci No", "Ad Soyad"])
        self.dersteki_ogrenciler_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.dersteki_ogrenciler_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        search_layout.addLayout(ders_secim_layout);
        search_layout.addWidget(self.dersteki_ogrenciler_table)

        table_group = QGroupBox("Mevcut Dersler")
        table_layout = QVBoxLayout(table_group)

        self.ders_table = QTableWidget(0, 5)
        self.ders_table.setHorizontalHeaderLabels(["Ders Kodu", "Ders Adı", "Öğretim Elemanı", "Sınıf", "Yapısı"])
        self.ders_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.ders_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.ders_table.itemClicked.connect(self.on_ders_clicked)

        table_layout.addWidget(self.ders_table)

        layout.addWidget(file_group);
        layout.addWidget(search_group);
        layout.addWidget(table_group)

        self.tab_widget.addTab(tab, "Ders Listesi")

    def create_ogrenci_listesi_tab(self):
        """Öğrenci listesi yükleme tab'ını oluşturur."""
        tab = QWidget()
        layout = QVBoxLayout(tab)

        file_group = QGroupBox("Öğrenci Listesi Yükleme")
        file_layout = QVBoxLayout(file_group)

        self.ogrenci_dosya_yolu_label = QLabel("Dosya seçilmedi")
        self.ogrenci_dosya_sec_button = QPushButton("Excel Dosyası Seç");
        self.ogrenci_dosya_sec_button.clicked.connect(self.select_ogrenci_listesi_file)
        self.ogrenci_yukle_button = QPushButton("Öğrenci Listesini Yükle");
        self.ogrenci_yukle_button.clicked.connect(self.upload_ogrenci_listesi)

        file_layout.addWidget(self.ogrenci_dosya_yolu_label);
        file_layout.addWidget(self.ogrenci_dosya_sec_button);
        file_layout.addWidget(self.ogrenci_yukle_button)

        self.ogrenci_bilgi_label = QLabel("Sisteme Kayıtlı Toplam Öğrenci Sayısı: 0")
        file_layout.addWidget(self.ogrenci_bilgi_label)

        search_group = QGroupBox("Öğrenci Arama")
        search_layout = QVBoxLayout(search_group)

        search_form_layout = QHBoxLayout()
        self.ogrenci_arama_input = QLineEdit(placeholderText="Öğrenci numarasını girin...")
        arama_button = QPushButton("Ara");
        arama_button.clicked.connect(self.search_ogrenci)
        search_form_layout.addWidget(QLabel("Öğrenci No:"));
        search_form_layout.addWidget(self.ogrenci_arama_input);
        search_form_layout.addWidget(arama_button)

        self.ogrenci_arama_sonuc_label = QLabel("Öğrenci Bilgileri: -")
        self.ogrenci_arama_sonuc_label.setStyleSheet("font-weight: bold; color: #2c3e50;")

        self.ogrenci_dersleri_table = QTableWidget(0, 2)
        self.ogrenci_dersleri_table.setHorizontalHeaderLabels(["Ders Kodu", "Ders Adı"])
        self.ogrenci_dersleri_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.ogrenci_dersleri_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        search_layout.addLayout(search_form_layout);
        search_layout.addWidget(self.ogrenci_arama_sonuc_label);
        search_layout.addWidget(self.ogrenci_dersleri_table)

        table_group = QGroupBox("Mevcut Öğrenciler")
        table_layout = QVBoxLayout(table_group)

        self.ogrenci_table = QTableWidget(0, 3)
        self.ogrenci_table.setHorizontalHeaderLabels(["Öğrenci No", "Ad Soyad", "Sınıf"])
        self.ogrenci_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.ogrenci_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.ogrenci_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        table_layout.addWidget(self.ogrenci_table)

        layout.addWidget(file_group);
        layout.addWidget(search_group);
        layout.addWidget(table_group)

        self.tab_widget.addTab(tab, "Öğrenci Listesi")

    def create_sinav_planlama_tab(self):
        """Sınav planlama tab'ını oluşturur."""
        tab = QWidget()
        layout = QHBoxLayout(tab)

        # Sol taraf: Kısıtlar
        kistler_group = QGroupBox("Kısıtlar (Gerekli Ayarlar)")
        kistler_layout = QVBoxLayout(kistler_group)

        ders_secim_group = QGroupBox("1. Programa Dahil Edilecek Dersler")
        ders_secim_layout = QVBoxLayout(ders_secim_group)
        self.ders_secim_listesi = QListWidget();
        self.ders_secim_listesi.setMaximumHeight(200)
        ders_secim_layout.addWidget(self.ders_secim_listesi)
        ders_buton_layout = QHBoxLayout()
        self.tumunu_sec_button = QPushButton("Tümünü Seç");
        self.tumunu_sec_button.clicked.connect(self.select_all_courses)
        self.hicbirini_secme_button = QPushButton("Hiçbirini Seçme");
        self.hicbirini_secme_button.clicked.connect(self.deselect_all_courses)
        ders_buton_layout.addWidget(self.tumunu_sec_button);
        ders_buton_layout.addWidget(self.hicbirini_secme_button)
        ders_secim_layout.addLayout(ders_buton_layout)

        sinav_turu_group = QGroupBox("2. Sınav Türü")
        sinav_turu_layout = QFormLayout(sinav_turu_group)
        self.sinav_turu_combobox = QComboBox();
        self.sinav_turu_combobox.addItems(["Vize", "Final", "Bütünleme", "Quiz"])
        sinav_turu_layout.addRow("Sınav Türü:", self.sinav_turu_combobox)

        tarih_group = QGroupBox("3. Sınav Tarihleri ve Günleri")
        tarih_layout = QFormLayout(tarih_group)
        self.baslangic_tarihi = QDateEdit(calendarPopup=True, date=QDate.currentDate())
        self.bitis_tarihi = QDateEdit(calendarPopup=True, date=QDate.currentDate().addDays(7))
        dahil_olmayan_gunler_layout = QHBoxLayout()
        self.cumartesi_check = QCheckBox("Cumartesi");
        self.pazar_check = QCheckBox("Pazar")
        dahil_olmayan_gunler_layout.addWidget(self.cumartesi_check);
        dahil_olmayan_gunler_layout.addWidget(self.pazar_check)
        tarih_layout.addRow("Başlangıç Tarihi:", self.baslangic_tarihi);
        tarih_layout.addRow("Bitiş Tarihi:", self.bitis_tarihi);
        tarih_layout.addRow("Dahil Olmayan Günler:", dahil_olmayan_gunler_layout)

        sure_group = QGroupBox("4. Sınav ve Bekleme Süreleri")
        sure_layout = QFormLayout(sure_group)
        self.varsayilan_sure = QSpinBox(minimum=15, maximum=180, value=75, singleStep=5)
        self.varsayilan_bekleme = QSpinBox(minimum=0, maximum=60, value=15, singleStep=5)
        sure_layout.addRow("Varsayılan Sınav Süresi (dk):", self.varsayilan_sure);
        sure_layout.addRow("Sınav Arası Bekleme Süresi (dk):", self.varsayilan_bekleme)

        istisna_group = QGroupBox("5. İstisna Süreler")
        istisna_layout = QVBoxLayout(istisna_group)
        istisna_ders_layout = QHBoxLayout()
        self.istisna_ders_combobox = QComboBox();
        self.istisna_ders_combobox.addItem("Ders seçin...", -1)
        self.istisna_sure_spinbox = QSpinBox(minimum=15, maximum=300, value=75, singleStep=5)
        self.istisna_ekle_button = QPushButton("Ekle");
        self.istisna_ekle_button.clicked.connect(self.add_exception_time)
        istisna_ders_layout.addWidget(QLabel("Ders:"));
        istisna_ders_layout.addWidget(self.istisna_ders_combobox);
        istisna_ders_layout.addWidget(QLabel("Süre (dk):"));
        istisna_ders_layout.addWidget(self.istisna_sure_spinbox);
        istisna_ders_layout.addWidget(self.istisna_ekle_button)
        self.istisna_listesi = QListWidget();
        self.istisna_listesi.setMaximumHeight(100)
        istisna_layout.addLayout(istisna_ders_layout);
        istisna_layout.addWidget(self.istisna_listesi)

        ek_kistlar_group = QGroupBox("6. Ek Kısıtlar")
        ek_kistlar_layout = QVBoxLayout(ek_kistlar_group)
        self.ayni_zamanda_sinav_yok_check = QCheckBox("Aynı zamanda sınav yapılmasın");
        self.ayni_zamanda_sinav_yok_check.setToolTip("Bu seçenek aktif olduğunda hiçbir dersin sınavı aynı anda olamaz")
        ek_kistlar_layout.addWidget(self.ayni_zamanda_sinav_yok_check)

        self.program_olustur_button = QPushButton("✨ Sınav Programını Oluştur ✨");
        self.program_olustur_button.clicked.connect(self.generate_schedule)
        self.program_olustur_button.setStyleSheet(
            "QPushButton { padding: 15px; font-size: 16px; font-weight: bold; background-color: #3498db; color: white; border: none; border-radius: 8px; } QPushButton:hover { background-color: #2980b9; }")

        kistler_layout.addWidget(ders_secim_group);
        kistler_layout.addWidget(sinav_turu_group);
        kistler_layout.addWidget(tarih_group);
        kistler_layout.addWidget(sure_group);
        kistler_layout.addWidget(istisna_group);
        kistler_layout.addWidget(ek_kistlar_group);
        kistler_layout.addStretch();
        kistler_layout.addWidget(self.program_olustur_button)

        # Sağ taraf: Sonuçlar
        sonuclar_group = QGroupBox("Oluşturulan Sınav Programı")
        sonuclar_layout = QVBoxLayout(sonuclar_group)

        self.sonuc_table = QTableWidget(0, 6)
        self.sonuc_table.setHorizontalHeaderLabels(
            ["Tarih", "Saat", "Ders Kodu", "Ders Adı", "Derslik(ler)", "Öğrenci Sayısı"])
        self.sonuc_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);
        self.sonuc_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows);
        self.sonuc_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sonuc_table.itemDoubleClicked.connect(self.open_seating_plan)

        button_layout = QHBoxLayout()
        self.excel_aktar_button = QPushButton("📊 Excel'e Aktar");
        self.excel_aktar_button.clicked.connect(self.export_to_excel)
        self.excel_aktar_button.setStyleSheet(
            "QPushButton { background-color: #27ae60; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #229954; }")

        self.oturma_plani_button = QPushButton("🪑 Oturma Planları");
        self.oturma_plani_button.clicked.connect(self.show_seating_plans)
        self.oturma_plani_button.setStyleSheet(
            "QPushButton { background-color: #e67e22; color: white; padding: 8px 16px; border: none; border-radius: 4px; } QPushButton:hover { background-color: #d35400; }")

        button_layout.addWidget(self.excel_aktar_button);
        button_layout.addWidget(self.oturma_plani_button);
        button_layout.addStretch()

        sonuclar_layout.addWidget(self.sonuc_table);
        sonuclar_layout.addLayout(button_layout)

        layout.addWidget(kistler_group, 1);
        layout.addWidget(sonuclar_group, 2)

        self.oturma_plani_button.setEnabled(False)
        self.tab_widget.addTab(tab, "Sınav Planlama")

    def on_bolum_changed(self, bolum_adi):
        """Bölüm değiştiğinde ilgili verileri günceller."""
        if bolum_adi in self.bolumler_map:
            self.selected_bolum_id = self.bolumler_map[bolum_adi]
            # Tüm tab'lardaki verileri yenile
            self.load_derslikler()
            self.load_dersler_to_table()
            self.load_ogrenciler_to_table()
            self.update_ogrenci_sayisi_label()
            self.populate_ders_combobox()

            # Sınav planlama tab'ını yenile
            self.populate_ders_secim_listesi()
            self.populate_istisna_ders_combobox()
            self.sonuc_table.setRowCount(0)
            self.istisna_listesi.clear()
            self.oturma_plani_button.setEnabled(False)

            # Arama tablolarını temizle
            if hasattr(self, 'dersteki_ogrenciler_table'): self.dersteki_ogrenciler_table.setRowCount(0)
            if hasattr(self, 'ogrenci_dersleri_table'):
                self.ogrenci_dersleri_table.setRowCount(0)
                self.ogrenci_arama_sonuc_label.setText("Öğrenci Bilgileri: -")

    def toggle_bolum_combobox(self, text):
        """Rol Admin olarak seçilirse bölüm seçeneğini pasif yapar."""
        self.bolum_combobox.setEnabled(text != "Admin")

    def populate_bolum_combobox(self):
        """Bölüm seçimi dropdown menüsünü doldurur."""
        db = DatabaseManager()
        bolumler = db.get_all_bolumler()
        db.close()

        self.bolum_secim_combobox.clear()
        self.bolum_combobox.clear()
        self.bolumler_map.clear()

        for bolum_id, bolum_adi in bolumler:
            self.bolum_secim_combobox.addItem(bolum_adi, bolum_id)
            self.bolum_combobox.addItem(bolum_adi, bolum_id)
            self.bolumler_map[bolum_adi] = bolum_id

    def load_users_to_table(self):
        """Kullanıcıları veritabanından çeker ve tabloyu doldurur."""
        db = DatabaseManager()
        users = db.get_all_users()
        db.close()

        self.user_table.setRowCount(len(users))
        for row_num, (user_id, eposta, rol, bolum_adi) in enumerate(users):
            self.user_table.setItem(row_num, 0, QTableWidgetItem(str(user_id)))
            self.user_table.setItem(row_num, 1, QTableWidgetItem(eposta))
            self.user_table.setItem(row_num, 2, QTableWidgetItem(rol))
            self.user_table.setItem(row_num, 3, QTableWidgetItem(bolum_adi if bolum_adi else "-"))

    def add_user(self):
        """Formdaki bilgileri alıp yeni kullanıcı ekler."""
        eposta = self.eposta_input.text().strip()
        sifre = self.sifre_input.text()
        rol = self.rol_combobox.currentText()
        bolum_id = self.bolum_combobox.currentData() if rol == "Bölüm Koordinatörü" else None

        if not eposta or not sifre:
            QMessageBox.warning(self, "Eksik Bilgi", "E-posta ve şifre alanları boş bırakılamaz.")
            return

        db = DatabaseManager()
        result = db.add_user(eposta, sifre, rol, bolum_id)
        db.close()

        if result is True:
            QMessageBox.information(self, "Başarılı", "Yeni kullanıcı başarıyla eklendi.")
            self.load_users_to_table()
            self.eposta_input.clear();
            self.sifre_input.clear()
        else:
            QMessageBox.critical(self, "Hata", f"Kullanıcı eklenemedi: {result}")

    def delete_user(self):
        """Seçili kullanıcıyı siler."""
        selected_row = self.user_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Seçim Yapılmadı", "Lütfen silmek için bir kullanıcı seçin.")
            return

        user_id = int(self.user_table.item(selected_row, 0).text())
        eposta = self.user_table.item(selected_row, 1).text()

        if user_id == 1:  # Ana Admin koruması
            QMessageBox.critical(self, "İşlem Reddedildi", "Ana Admin kullanıcısı (ID: 1) silinemez.")
            return

        reply = QMessageBox.question(self, 'Kullanıcı Silme',
                                     f"'{eposta}' kullanıcısını silmek istediğinizden emin misiniz?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                     QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            db = DatabaseManager()
            if db.delete_user(user_id):
                QMessageBox.information(self, "Başarılı", "Kullanıcı başarıyla silindi.")
                self.load_users_to_table()
            else:
                QMessageBox.critical(self, "Hata", "Kullanıcı silinirken bir hata oluştu.")
            db.close()

    # --- Derslik Yönetimi Metodları ---
    def add_derslik(self):
        if not self.selected_bolum_id:
            QMessageBox.warning(self, "Bölüm Seçilmedi", "Lütfen önce bir bölüm seçin.")
            return

        data = [i.text().strip() for i in self.derslik_inputs.values()]
        if not all(data):
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen tüm alanları doldurun.")
            return

        db = DatabaseManager()
        if db.add_derslik((*data, self.selected_bolum_id)):
            QMessageBox.information(self, "Başarılı", "Derslik eklendi.")
            self.load_derslikler()
            [i.clear() for i in self.derslik_inputs.values()]
        else:
            QMessageBox.critical(self, "Hata", "Derslik eklenemedi.")
        db.close()

    def delete_derslik(self):
        if self.derslik_table.currentRow() < 0:
            QMessageBox.warning(self, "Seçim Yapılmadı", "Silmek için bir derslik seçin.")
            return

        derslik_id = int(self.derslik_table.item(self.derslik_table.currentRow(), 0).text())
        if QMessageBox.question(self, 'Onay', f"ID: {derslik_id} olan dersliği silmek istediğinizden emin misiniz?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            db = DatabaseManager()
            if db.delete_derslik(derslik_id):
                QMessageBox.information(self, "Başarılı", "Derslik silindi.")
                self.load_derslikler()
            else:
                QMessageBox.critical(self, "Hata", "Derslik silinemedi.")
            db.close()

    def load_derslikler(self):
        if not self.selected_bolum_id: return

        db = DatabaseManager()
        derslikler = db.get_derslikler_by_bolum(self.selected_bolum_id)
        db.close()

        self.derslik_table.setRowCount(len(derslikler))
        for r, row in enumerate(derslikler):
            for c, d in enumerate(row):
                self.derslik_table.setItem(r, c, QTableWidgetItem(str(d)))

    # --- Dosya Yükleme ve İşleme Metodları ---
    def select_file(self, label_widget):
        file_name, _ = QFileDialog.getOpenFileName(self, "Excel Dosyası Seç", "", "Excel Dosyaları (*.xlsx *.xls)")
        if file_name: label_widget.setText(file_name)
        return file_name

    def select_ders_listesi_file(self):
        self.ders_listesi_path = self.select_file(self.ders_dosya_yolu_label)

    def select_ogrenci_listesi_file(self):
        self.ogrenci_listesi_path = self.select_file(self.ogrenci_dosya_yolu_label)

    def upload_ders_listesi(self):
        if not self.selected_bolum_id:
            QMessageBox.warning(self, "Bölüm Seçilmedi", "Lütfen önce bir bölüm seçin.")
            return
        if not self.ders_listesi_path:
            QMessageBox.warning(self, "Dosya Seçilmedi", "Lütfen bir dosya seçin.")
            return

        data = []
        try:
            workbook = openpyxl.load_workbook(self.ders_listesi_path, data_only=True)
            sheet = workbook.active
            mevcut_sinif, mevcut_yapi = 0, "Zorunlu"

            for row in sheet.iter_rows(min_row=1, values_only=True):
                cell_values = [str(cell) if cell is not None else "" for cell in row]
                first_cell, second_cell = cell_values[0], cell_values[1]

                class_header_text = first_cell if "Sınıf" in first_cell else second_cell
                if "Sınıf" in class_header_text:
                    match = re.search(r'\d+', class_header_text)
                    if match:
                        mevcut_sinif = int(match.group(0));
                        mevcut_yapi = "Zorunlu";
                        continue
                if "SEÇMELİ" in first_cell or "SEÇMELİ" in second_cell:
                    mevcut_yapi = "Seçmeli";
                    continue
                if first_cell == "DERS KODU" or not any(row): continue

                if first_cell and mevcut_sinif > 0:
                    data.append(
                        (first_cell, cell_values[1], cell_values[2], mevcut_sinif, mevcut_yapi, self.selected_bolum_id))
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Excel dosyası işlenirken bir hata oluştu: {e}");
            return

        if not data:
            QMessageBox.warning(self, "Veri Bulunamadı",
                                "Excel dosyasında beklenen formatta hiçbir ders verisi bulunamadı.");
            return

        if QMessageBox.question(self, 'Onay',
                                f"Excel dosyasından {len(data)} ders bulundu. Mevcut dersler silinip bunlar eklenecektir. Onaylıyor musunuz?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            db = DatabaseManager()
            db.delete_dersler_by_bolum(self.selected_bolum_id)
            if db.add_dersler_bulk(data):
                QMessageBox.information(self, "Başarılı", "Ders listesi başarıyla yüklendi.")
                self.load_dersler_to_table();
                self.populate_ders_combobox()
                self.populate_ders_secim_listesi();
                self.populate_istisna_ders_combobox()
            else:
                QMessageBox.critical(self, "Hata", "Dersler veritabanına kaydedilirken bir hata oluştu.")
            db.close()

    def upload_ogrenci_listesi(self):
        if not self.selected_bolum_id:
            QMessageBox.warning(self, "Bölüm Seçilmedi", "Lütfen önce bir bölüm seçin.");
            return
        if not self.ogrenci_listesi_path:
            QMessageBox.warning(self, "Dosya Seçilmedi", "Lütfen bir dosya seçin.");
            return

        try:
            df = pd.read_excel(self.ogrenci_listesi_path)
            sutun_map = {'no': self._find_column_name(df.columns, ['OGRENCI NO', 'Öğrenci No']),
                         'ad_soyad': self._find_column_name(df.columns, ['AD SOYAD', 'Ad Soyad']),
                         'sinif': self._find_column_name(df.columns, ['SINIF', 'Sınıf']),
                         'ders_kodu': self._find_column_name(df.columns, ['DERS KODU', 'Ders Kodu', 'Ders'])}
            if not all(sutun_map.values()):
                QMessageBox.critical(self, "Sütun Hatası",
                                     f"Excel'de şu temel sütunlar bulunamadı: {[k for k, v in sutun_map.items() if v is None]}");
                return

            db = DatabaseManager();
            ders_id_map = db.get_ders_id_map_by_bolum(self.selected_bolum_id);
            db.close()
            ogrenciler, links = set(), []
            for _, r in df.iterrows():
                try:
                    sinif_int = int(str(r[sutun_map['sinif']]).split('.')[0].strip())
                except:
                    QMessageBox.critical(self, "Veri Hatası",
                                         f"'{r[sutun_map['sinif']]}' geçerli bir sınıf numarası değil."); return

                ogrenciler.add((str(r[sutun_map['no']]), r[sutun_map['ad_soyad']], sinif_int, self.selected_bolum_id))
                ders_kodu = r[sutun_map['ders_kodu']]
                if ders_kodu in ders_id_map:
                    links.append((str(r[sutun_map['no']]), ders_id_map[ders_kodu]))
                else:
                    QMessageBox.warning(self, "Hata", f"'{ders_kodu}' kodlu ders sistemde yok."); return
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Dosya okunamadı veya işlenemedi: {e}");
            return

        msg = (f"Excel dosyasından {len(ogrenciler)} öğrenci ve {len(links)} ders kaydı bulundu.\n\n"
               f"Mevcut öğrenci bilgileri güncellenecek, yeni öğrenciler eklenecektir.\n"
               f"Mevcut öğrenci-ders ilişkileri korunacak, yeni ilişkiler eklenecektir.\n\n"
               f"Devam etmek istiyor musunuz?")
        if QMessageBox.question(self, 'Onay', msg,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            db = DatabaseManager()
            s1 = db.update_or_insert_ogrenciler_bulk(list(ogrenciler));
            s2 = db.update_or_insert_ogrenci_ders_links_bulk(links)
            db.close()

            if s1 and s2:
                QMessageBox.information(self, "Başarılı",
                                        f"Öğrenci listesi güncellendi.\n• {len(ogrenciler)} öğrenci işlendi\n• {len(links)} ders kaydı işlendi")
                self.load_ogrenciler_to_table();
                self.update_ogrenci_sayisi_label()
                self.populate_ders_secim_listesi()
            else:
                QMessageBox.critical(self, "Hata", "Öğrenci verileri güncellenemedi.")

    def _find_column_name(self, df_columns, possible_names):
        return next((name for name in possible_names if name in df_columns), None)

    # --- Veri Yükleme ve Arayüz Güncelleme Metodları ---
    def load_dersler_to_table(self):
        if not self.selected_bolum_id: return
        db = DatabaseManager();
        dersler = db.get_dersler_by_bolum(self.selected_bolum_id);
        db.close()
        self.ders_table.setRowCount(len(dersler))
        for r, row in enumerate(dersler):
            for c, d in enumerate(row):
                self.ders_table.setItem(r, c, QTableWidgetItem(str(d)))

    def load_ogrenciler_to_table(self):
        if not self.selected_bolum_id: return
        db = DatabaseManager();
        ogrenciler = db.get_all_ogrenciler_by_bolum(self.selected_bolum_id);
        db.close()
        self.ogrenci_table.setRowCount(len(ogrenciler or []))
        for r, row in enumerate(ogrenciler or []):
            for c, d in enumerate(row):
                self.ogrenci_table.setItem(r, c, QTableWidgetItem(str(d)))

    def update_ogrenci_sayisi_label(self):
        if not self.selected_bolum_id: return
        db = DatabaseManager();
        count = db.get_ogrenci_sayisi_by_bolum(self.selected_bolum_id);
        db.close()
        self.ogrenci_bilgi_label.setText(f"Sisteme Kayıtlı Toplam Öğrenci Sayısı: {count}")

    def populate_ders_combobox(self):
        if not self.selected_bolum_id or not hasattr(self, 'ders_secim_combobox'): return
        db = DatabaseManager();
        dersler = db.get_all_dersler_by_bolum(self.selected_bolum_id);
        db.close()
        self.ders_secim_combobox.clear();
        self.ders_secim_combobox.addItem("Ders seçin...", -1)
        for ders_id, ders_kodu, ders_adi in dersler:
            self.ders_secim_combobox.addItem(f"{ders_kodu} - {ders_adi}", ders_id)

    # --- Sınav Planlama Metodları ---
    def populate_ders_secim_listesi(self):
        if not self.selected_bolum_id: return
        self.ders_secim_listesi.clear()
        db = DatabaseManager();
        dersler = db.get_ders_ve_ogrenci_sayilari(self.selected_bolum_id);
        db.close()
        for ders_id, ders_kodu, ders_adi, sinif, ogrenci_sayisi in dersler:
            item_text = f"[{ders_kodu}] {ders_adi} ({sinif}. Sınıf) - {ogrenci_sayisi} Öğrenci"
            list_item = QListWidgetItem(item_text)
            list_item.setFlags(list_item.flags() | Qt.ItemFlag.ItemIsUserCheckable);
            list_item.setCheckState(Qt.CheckState.Checked)
            list_item.setData(Qt.ItemDataRole.UserRole, (ders_id, ogrenci_sayisi))
            self.ders_secim_listesi.addItem(list_item)

    def populate_istisna_ders_combobox(self):
        if not self.selected_bolum_id: return
        db = DatabaseManager();
        dersler = db.get_all_dersler_by_bolum(self.selected_bolum_id);
        db.close()
        self.istisna_ders_combobox.clear();
        self.istisna_ders_combobox.addItem("Ders seçin...", -1)
        for ders_id, ders_kodu, ders_adi in dersler:
            self.istisna_ders_combobox.addItem(f"{ders_kodu} - {ders_adi}", ders_id)

    def generate_schedule(self):
        if not self.selected_bolum_id:
            QMessageBox.warning(self, "Bölüm Seçilmedi", "Lütfen önce bir bölüm seçin.");
            return

        constraints = {'baslangic_tarihi': self.baslangic_tarihi.date().toPyDate(),
                       'bitis_tarihi': self.bitis_tarihi.date().toPyDate(),
                       'cumartesi_haric': self.cumartesi_check.isChecked(), 'pazar_haric': self.pazar_check.isChecked(),
                       'sinav_suresi': self.varsayilan_sure.value(), 'bekleme_suresi': self.varsayilan_bekleme.value(),
                       'ayni_zamanda_sinav_yok': self.ayni_zamanda_sinav_yok_check.isChecked()}

        secili_dersler, secili_ders_idler = [], []
        for i in range(self.ders_secim_listesi.count()):
            item = self.ders_secim_listesi.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                ders_id, ogrenci_sayisi = item.data(Qt.ItemDataRole.UserRole)
                ders_text = item.text()
                ders_kodu = ders_text.split(']')[0][1:]
                ders_adi = ders_text.split('] ')[1].split(' (')[0]
                istisna_sure = self.get_exception_time(ders_id)
                secili_dersler.append(
                    {'id': ders_id, 'kod': ders_kodu, 'ad': ders_adi, 'ogrenci_sayisi': ogrenci_sayisi,
                     'sinav_suresi': istisna_sure or constraints['sinav_suresi']})
                secili_ders_idler.append(ders_id)

        if not secili_dersler:
            QMessageBox.warning(self, "Hata", "Hiç ders seçmediniz. En az bir ders seçmelisiniz.");
            return

        db = DatabaseManager()
        derslik_data = db.get_all_derslikler_by_bolum(self.selected_bolum_id)
        derslikler = [{'id': d[0], 'ad': d[1], 'kapasite': d[2], 'enine_sira': d[3], 'boyuna_sira': d[4]} for d in
                      derslik_data]
        ders_ogrencileri = db.get_ogrenciler_by_ders_ids(secili_ders_idler)
        db.close()

        if not derslikler:
            QMessageBox.critical(self, "Hata", "Hiç derslik yok! Önce derslik eklemelisiniz.");
            return

        scheduler = Scheduler(secili_dersler, derslikler, ders_ogrencileri, constraints)
        results, atanamayanlar = scheduler.create_schedule()

        self.sonuc_table.setRowCount(len(results))
        for row, result in enumerate(results):
            for col, key in enumerate(["tarih", "saat", "kod", "ad", "derslikler", "ogrenci_sayisi"]):
                self.sonuc_table.setItem(row, col, QTableWidgetItem(str(result.get(key, ''))))

        success_msg = f"✅ {len(results)} sınav başarıyla atandı!"
        if atanamayanlar: success_msg += f"\n\n⚠️ Atanamayan dersler:\n" + "\n".join(atanamayanlar)
        QMessageBox.information(self, "İşlem Tamamlandı", success_msg)
        self.oturma_plani_button.setEnabled(True)

    def select_all_courses(self):
        for i in range(self.ders_secim_listesi.count()): self.ders_secim_listesi.item(i).setCheckState(
            Qt.CheckState.Checked)

    def deselect_all_courses(self):
        for i in range(self.ders_secim_listesi.count()): self.ders_secim_listesi.item(i).setCheckState(
            Qt.CheckState.Unchecked)

    def add_exception_time(self):
        ders_id = self.istisna_ders_combobox.currentData()
        if ders_id == -1: QMessageBox.warning(self, "Ders Seçilmedi", "Lütfen bir ders seçin."); return
        sure, ders_text = self.istisna_sure_spinbox.value(), self.istisna_ders_combobox.currentText()
        item_text = f"{ders_text} - {sure} dk"
        list_item = QListWidgetItem(item_text);
        list_item.setData(Qt.ItemDataRole.UserRole, (ders_id, sure))
        self.istisna_listesi.addItem(list_item)
        self.istisna_ders_combobox.setCurrentIndex(0)

    def get_exception_time(self, ders_id):
        for i in range(self.istisna_listesi.count()):
            item = self.istisna_listesi.item(i)
            item_ders_id, sure = item.data(Qt.ItemDataRole.UserRole)
            if item_ders_id == ders_id: return sure
        return None

    def export_to_excel(self):
        if self.sonuc_table.rowCount() == 0:
            QMessageBox.warning(self, "Veri Yok", "Dışa aktarılacak program bulunmuyor.");
            return
        file_name, _ = QFileDialog.getSaveFileName(self, "Excel Olarak Kaydet", "sinav_programi.xlsx",
                                                   "Excel Dosyaları (*.xlsx)")
        if not file_name: return

        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter

            wb = Workbook();
            ws = wb.active;
            ws.title = "Sınav Programı"
            title_font = Font(name='Arial', size=16, bold=True, color='FFFFFF')
            header_font = Font(name='Arial', size=12, bold=True, color='FFFFFF')
            data_font = Font(name='Arial', size=11)
            title_fill = PatternFill(start_color='2E86AB', fill_type='solid')
            header_fill = PatternFill(start_color='A23B72', fill_type='solid')

            ws.merge_cells('A1:F1');
            ws[
                'A1'] = f"{self.bolum_secim_combobox.currentText().upper()} {self.sinav_turu_combobox.currentText().upper()} SINAV PROGRAMI"
            ws['A1'].font = title_font;
            ws['A1'].fill = title_fill;
            ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

            headers = ["Tarih", "Sınav Saati", "Ders Kodu", "Ders Adı", "Derslik(ler)", "Öğrenci Sayısı"]
            ws.append([]);
            ws.append(headers)
            for col in range(1, len(headers) + 1):
                ws.cell(row=3, column=col).font = header_font;
                ws.cell(row=3, column=col).fill = header_fill

            for row in range(self.sonuc_table.rowCount()):
                row_data = [self.sonuc_table.item(row, col).text() for col in range(self.sonuc_table.columnCount())]
                ws.append(row_data)

            for col, width in enumerate([12, 12, 15, 35, 20, 15], 1): ws.column_dimensions[
                get_column_letter(col)].width = width
            wb.save(file_name)
            QMessageBox.information(self, "Başarılı",
                                    f"📊 Excel dosyası başarıyla oluşturuldu!\n📁 Dosya Konumu: {file_name}")
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Excel oluşturulurken hata oluştu:\n{str(e)}")

    def open_seating_plan(self, item):
        row = item.row()
        sinav_bilgisi = {k: self.sonuc_table.item(row, i).text() for i, k in
                         enumerate(["tarih", "saat", "kod", "ad", "derslikler"])}
        db = DatabaseManager();
        ders_id_map = {v: k for k, v in db.get_ders_id_map_by_bolum(self.selected_bolum_id).items()};
        ders_id = ders_id_map.get(sinav_bilgisi['kod'])
        if not ders_id: QMessageBox.critical(self, "Hata", "Ders ID'si bulunamadı."); db.close(); return
        ogrenci_listesi = db.get_ogrenci_listesi_by_ders_id(ders_id);
        db.close()
        self.seating_plan_window = SeatingPlanWindow(sinav_bilgisi, ogrenci_listesi, self.selected_bolum_id)
        self.seating_plan_window.show()

    def show_seating_plans(self):
        if self.sonuc_table.rowCount() == 0:
            QMessageBox.warning(self, "Veri Yok", "Önce sınav programı oluşturun.");
            return
        from gui.seating_plans_window import SeatingPlansWindow
        self.seating_plans_window = SeatingPlansWindow(self.sonuc_table, self.selected_bolum_id)
        self.seating_plans_window.show()

    # --- Arama ve Listeleme Metodları ---
    def search_derslik(self):
        search_term = self.derslik_arama_input.text().strip()
        if not search_term or not self.selected_bolum_id: return

        db = DatabaseManager()
        derslik = db.get_derslik_by_kodu(search_term, self.selected_bolum_id)
        if not derslik:
            try:
                derslik = db.get_derslik_by_id_and_bolum(int(search_term), self.selected_bolum_id)
            except ValueError:
                pass
        db.close()

        if derslik:
            derslik_id, kod, ad, kap, en, boy, yapi = derslik
            self.derslik_bilgi_label.setText(
                f"Bilgiler: {ad} ({kod}) - Kapasite: {kap}, Sıra: {en}x{boy}, Yapı: {yapi}")
            self.gorsellestir_button.setEnabled(True);
            self.selected_derslik_id = derslik_id
        else:
            self.derslik_bilgi_label.setText("Derslik Bilgileri: Derslik bulunamadı")
            self.gorsellestir_button.setEnabled(False)
            QMessageBox.warning(self, "Bulunamadı", f"'{search_term}' ile eşleşen derslik bulunamadı.")

    def on_derslik_double_click(self, item):
        self.derslik_arama_input.setText(self.derslik_table.item(item.row(), 1).text())
        self.search_derslik()

    def edit_derslik(self):
        if self.derslik_table.currentRow() < 0: return
        derslik_id = int(self.derslik_table.item(self.derslik_table.currentRow(), 0).text())
        db = DatabaseManager();
        derslik = db.get_derslik_by_id(derslik_id);
        db.close()
        if not derslik: return

        from PyQt6.QtWidgets import QDialog, QDialogButtonBox
        dialog = QDialog(self);
        dialog.setWindowTitle("Derslik Düzenle");
        dialog.setModal(True);
        dialog.resize(400, 300)
        layout = QFormLayout(dialog)

        fields = ["Kodu", "Adı", "Kapasite", "Enine Sıra", "Boyuna Sıra", "Sıra Yapısı"]
        values = [derslik[1], derslik[2], str(derslik[3]), str(derslik[4]), str(derslik[5]), str(derslik[6])]
        inputs = {field: QLineEdit(value) for field, value in zip(fields, values)}
        for field, widget in inputs.items(): layout.addRow(f"Derslik {field}:", widget)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept);
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_values = [inputs[f].text().strip() for f in fields]
            if not all(new_values): QMessageBox.warning(self, "Eksik Bilgi", "Tüm alanları doldurun."); return
            try:
                kap, en, boy, yapi = int(new_values[2]), int(new_values[3]), int(new_values[4]), int(new_values[5])
                db = DatabaseManager()
                if db.update_derslik(derslik_id, new_values[0], new_values[1], kap, en, boy, yapi):
                    QMessageBox.information(self, "Başarılı", "Derslik güncellendi.");
                    self.load_derslikler()
                else:
                    QMessageBox.critical(self, "Hata", "Derslik güncellenemedi.")
                db.close()
            except ValueError:
                QMessageBox.warning(self, "Geçersiz Veri", "Kapasite ve sıra bilgileri sayı olmalıdır.")

    def show_derslik_visualization(self):
        if not hasattr(self, 'selected_derslik_id') or not self.selected_derslik_id: return
        db = DatabaseManager();
        derslik = db.get_derslik_by_id(self.selected_derslik_id);
        db.close()
        if not derslik: return

        from gui.derslik_visualization_dialog import DerslikVisualizationDialog
        dialog = DerslikVisualizationDialog(derslik, self)
        dialog.exec()

    def search_ogrenci(self):
        ogrenci_no = self.ogrenci_arama_input.text().strip()
        if not self.selected_bolum_id or not ogrenci_no: return

        db = DatabaseManager()
        ogrenci = db.get_ogrenci_by_no(ogrenci_no, self.selected_bolum_id)
        if not ogrenci:
            self.ogrenci_arama_sonuc_label.setText("Öğrenci Bilgileri: Öğrenci bulunamadı");
            self.ogrenci_dersleri_table.setRowCount(0);
            db.close()
            QMessageBox.warning(self, "Bulunamadı", f"'{ogrenci_no}' numaralı öğrenci bulunamadı.");
            return

        self.ogrenci_arama_sonuc_label.setText(f"Öğrenci: {ogrenci[1]}")
        dersler = db.get_ogrenci_dersleri(ogrenci_no, self.selected_bolum_id)
        self.ogrenci_dersleri_table.setRowCount(len(dersler))
        for r, (ders_kodu, ders_adi) in enumerate(dersler):
            self.ogrenci_dersleri_table.setItem(r, 0, QTableWidgetItem(ders_kodu));
            self.ogrenci_dersleri_table.setItem(r, 1, QTableWidgetItem(ders_adi))
        db.close()

    def list_ogrenciler_for_ders(self):
        ders_id = self.ders_secim_combobox.currentData()
        if not self.selected_bolum_id or ders_id == -1: self.dersteki_ogrenciler_table.setRowCount(0); return

        db = DatabaseManager();
        ogrenciler = db.get_ders_ogrencileri(ders_id, self.selected_bolum_id);
        db.close()
        self.dersteki_ogrenciler_table.setRowCount(len(ogrenciler))
        for r, (ogrenci_no, ad_soyad) in enumerate(ogrenciler):
            self.dersteki_ogrenciler_table.setItem(r, 0, QTableWidgetItem(ogrenci_no));
            self.dersteki_ogrenciler_table.setItem(r, 1, QTableWidgetItem(ad_soyad))

    def on_ders_clicked(self, item):
        ders_kodu = self.ders_table.item(item.row(), 0).text()
        index = self.ders_secim_combobox.findText(ders_kodu, Qt.MatchFlag.MatchStartsWith)
        if index >= 0: self.ders_secim_combobox.setCurrentIndex(index)

    def logout(self):
        """Çıkış yapar ve login penceresine döner."""
        if QMessageBox.question(self, 'Çıkış Onayı', 'Çıkış yapmak istediğinizden emin misiniz?',
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            from gui.login_window import LoginWindow
            self.login_window = LoginWindow();
            self.login_window.show();
            self.close()