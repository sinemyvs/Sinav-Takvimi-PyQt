# gui/seating_plan_window.py

from PyQt6.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QPushButton, QMessageBox, QFileDialog, QLabel
from PyQt6.QtGui import QPainter, QPen, QFont
from PyQt6.QtCore import Qt
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from database.database_manager import DatabaseManager


class SeatingPlanWidget(QWidget):
    """Oturma planını görsel olarak çizen özel widget."""

    def __init__(self, ogrenci_listesi, sutun_sayisi, sira_sayisi):
        super().__init__()
        self.ogrenci_listesi = ogrenci_listesi
        self.sutun_sayisi = sutun_sayisi if sutun_sayisi > 0 else 1
        self.sira_sayisi = sira_sayisi if sira_sayisi > 0 else 1
        self.setMinimumSize(400, 400)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        slot_width = self.width() / self.sutun_sayisi
        slot_height = self.height() / self.sira_sayisi

        ogrenci_index = 0
        font = QFont('Arial', 8)
        painter.setFont(font)

        for row in range(self.sira_sayisi):
            for col in range(self.sutun_sayisi):
                if ogrenci_index < len(self.ogrenci_listesi):
                    x = col * slot_width
                    y = row * slot_height

                    rect = self.rect().adjusted(int(x), int(y), int(x + slot_width - 1), int(y + slot_height - 1))
                    rect.setWidth(int(slot_width * 0.9))
                    rect.setHeight(int(slot_height * 0.9))
                    rect.moveTopLeft(int(x + slot_width * 0.05), int(y + slot_height * 0.05))

                    painter.setPen(QPen(Qt.GlobalColor.black, 1))
                    painter.drawRect(rect)

                    ogrenci_no, ogrenci_ad = self.ogrenci_listesi[ogrenci_index]
                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"{ogrenci_no}\n{ogrenci_ad}")
                    ogrenci_index += 1
                else:
                    break
            if ogrenci_index >= len(self.ogrenci_listesi): break


class SeatingPlanWindow(QMainWindow):
    def __init__(self, sinav_bilgisi, ogrenci_listesi, bolum_id):
        super().__init__()
        self.sinav_bilgisi = sinav_bilgisi
        self.ogrenci_listesi = ogrenci_listesi
        self.bolum_id = bolum_id
        # Basitlik adına ilk dersliği alıyoruz
        self.derslik_adi = sinav_bilgisi['derslikler'].split(',')[0].strip()

        self.sutun_sayisi, self.sira_sayisi = self.get_derslik_details()

        self.setWindowTitle(f"Oturma Planı - {self.sinav_bilgisi['kod']}")
        self.setMinimumSize(800, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        info_label = QLabel(f"<b>Ders:</b> {self.sinav_bilgisi['ad']} ({self.sinav_bilgisi['kod']})<br>"
                            f"<b>Tarih/Saat:</b> {self.sinav_bilgisi['tarih']} - {self.sinav_bilgisi['saat']}<br>"
                            f"<b>Derslik:</b> {self.derslik_adi} ({len(self.ogrenci_listesi)} öğrenci)")
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.pdf_button = QPushButton("Oturma Planını PDF Olarak Kaydet")
        self.pdf_button.clicked.connect(self.save_as_pdf)

        seating_plan_view = SeatingPlanWidget(self.ogrenci_listesi, self.sutun_sayisi, self.sira_sayisi)

        layout.addWidget(info_label)
        layout.addWidget(self.pdf_button)
        layout.addWidget(seating_plan_view, 1)

    def get_derslik_details(self):
        db = DatabaseManager()
        details = db.get_derslik_details_by_name(self.derslik_adi, self.bolum_id)
        db.close()
        if details:
            return details  # (enine_sira, boyuna_sira)
        return 7, 9  # Bulunamazsa varsayılan

    def save_as_pdf(self):
        file_name, _ = QFileDialog.getSaveFileName(self, "PDF Olarak Kaydet",
                                                   f"{self.sinav_bilgisi['kod']}_oturma_plani.pdf",
                                                   "PDF Dosyaları (*.pdf)")
        if not file_name: return

        try:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            
            # Türkçe karakter desteği için font kaydet
            try:
                pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
                pdfmetrics.registerFont(TTFont('Arial-Bold', 'arialbd.ttf'))
            except:
                pass
            
            c = canvas.Canvas(file_name, pagesize=letter)
            width, height = letter
            c.setFont("Arial-Bold", 16)
            c.drawCentredString(width / 2.0, height - inch,
                                f"{self.sinav_bilgisi['kod']} - {self.sinav_bilgisi['ad']} Sınavı Oturma Planı")
            c.setFont("Arial", 12)
            c.drawCentredString(width / 2.0, height - 1.25 * inch,
                                f"Tarih: {self.sinav_bilgisi['tarih']} - Saat: {self.sinav_bilgisi['saat']} - Derslik: {self.derslik_adi}")

            c.setFont("Arial", 8)
            start_x, start_y = 1 * inch, height - 2 * inch
            slot_width, slot_height = 0.8 * inch, 0.4 * inch

            ogrenci_index = 0
            for row in range(self.sira_sayisi):
                for col in range(self.sutun_sayisi):
                    if ogrenci_index < len(self.ogrenci_listesi):
                        x, y = start_x + col * slot_width, start_y - row * slot_height
                        c.rect(x, y, slot_width * 0.9, slot_height * 0.9)
                        ogrenci_no, ogrenci_ad = self.ogrenci_listesi[ogrenci_index]
                        c.drawString(x + 5, y + 15, f"{ogrenci_no}")
                        c.drawString(x + 5, y + 5, f"{ogrenci_ad[:12]}")
                        ogrenci_index += 1
                    else:
                        break
                if ogrenci_index >= len(self.ogrenci_listesi): break

            c.save()
            QMessageBox.information(self, "Başarılı", f"Oturma planı başarıyla '{file_name}' olarak kaydedildi.")
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"PDF oluşturulurken bir hata oluştu: {e}")