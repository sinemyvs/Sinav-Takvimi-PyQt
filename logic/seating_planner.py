# Oturma planı oluşturma sınıfı
# Öğrencileri sınıflara yerleştirir

from typing import List, Dict, Tuple, Set
from datetime import datetime

class SeatingPlanner:
    def __init__(self, derslikler, ogrenci_listesi):
        self.derslikler = derslikler
        self.ogrenci_listesi = ogrenci_listesi
        self.oturma_planlari = {}
        
    def create_seating_plan(self, sinav_bilgisi, ders_id):
        # Sınav için oturma planı oluştur
        # Sınav bilgilerini al
        tarih = sinav_bilgisi.get('tarih')
        saat = sinav_bilgisi.get('saat')
        derslikler = sinav_bilgisi.get('derslikler', '').split(', ')
        
        # Derslik bilgilerini al
        derslik_detaylari = []
        for derslik_adi in derslikler:
            derslik_adi = derslik_adi.strip()
            derslik_info = self._find_classroom_info(derslik_adi)
            if derslik_info:
                derslik_detaylari.append(derslik_info)
        
        if not derslik_detaylari:
            return None, "Derslik bilgileri bulunamadı"
        
        # Öğrenci listesini al
        ogrenciler = self._get_students_for_exam(ders_id)
        if not ogrenciler:
            return None, "Bu sınav için öğrenci bulunamadı"
        
        # Oturma planını oluştur
        oturma_plani = self._assign_students_to_seats(ogrenciler, derslik_detaylari)
        
        if not oturma_plani:
            return None, "Öğrenciler için yeterli yer bulunamadı"
        
        # Sonuçları formatla
        formatted_plan = self._format_seating_plan(oturma_plani, sinav_bilgisi)
        
        return formatted_plan, None
    
    def _find_classroom_info(self, derslik_adi):
        """Derslik adına göre derslik bilgilerini bulur"""
        for derslik in self.derslikler:
            if derslik.get('ad') == derslik_adi or derslik.get('kodu') == derslik_adi:
                return derslik
        return None
    
    def _get_students_for_exam(self, ders_id):
        """Belirli bir ders için öğrenci listesini döndürür"""
        # Bu fonksiyon veritabanından öğrenci listesini alacak
        # Şimdilik mock data döndürüyoruz
        return self.ogrenci_listesi
    
    def _assign_students_to_seats(self, ogrenciler, derslik_detaylari):
        """Öğrencileri dersliklere yerleştirir - eşit dağıtım"""
        oturma_plani = {}
        
        # Önce tüm derslikleri hazırla
        for derslik in derslik_detaylari:
            derslik_adi = derslik['ad']
            kapasite = derslik['kapasite']
            enine_sira = derslik['enine_sira']
            boyuna_sira = derslik['boyuna_sira']
            
            oturma_plani[derslik_adi] = {
                'derslik_adi': derslik_adi,
                'kapasite': kapasite,
                'enine_sira': enine_sira,
                'boyuna_sira': boyuna_sira,
                'oturma_yerleri': []
            }
        
        # Öğrencileri dersliklere eşit dağıt
        ogrenci_index = 0
        derslik_index = 0
        
        while ogrenci_index < len(ogrenciler) and derslik_index < len(derslik_detaylari):
            derslik = derslik_detaylari[derslik_index]
            derslik_adi = derslik['ad']
            derslik_plani = oturma_plani[derslik_adi]
            
            # Bu dersliğe öğrenci yerleştir
            ogrenci_yerlestirildi = False
            
            for sira in range(derslik['enine_sira']):
                for sutun in range(derslik['boyuna_sira']):
                    if (ogrenci_index < len(ogrenciler) and 
                        len(derslik_plani['oturma_yerleri']) < derslik['kapasite']):
                        
                        ogrenci = ogrenciler[ogrenci_index]
                        oturma_yeri = {
                            'ogrenci_no': ogrenci.get('ogrenci_no', ''),
                            'ad_soyad': ogrenci.get('ad_soyad', ''),
                            'sira': sira + 1,
                            'sutun': sutun + 1,
                            'pozisyon': f"{sira + 1},{sutun + 1}"
                        }
                        derslik_plani['oturma_yerleri'].append(oturma_yeri)
                        ogrenci_index += 1
                        ogrenci_yerlestirildi = True
                    else:
                        break
                if ogrenci_index >= len(ogrenciler) or len(derslik_plani['oturma_yerleri']) >= derslik['kapasite']:
                    break
            
            # Eğer bu dersliğe öğrenci yerleştirilemediyse, bir sonraki dersliğe geç
            if not ogrenci_yerlestirildi:
                derslik_index += 1
            else:
                # Bu dersliğe öğrenci yerleştirildi, bir sonraki dersliğe geç
                derslik_index += 1
        
        return oturma_plani
    
    def _format_seating_plan(self, oturma_plani, sinav_bilgisi):
        """Oturma planını görüntüleme için formatlar"""
        formatted_plan = {
            'sinav_bilgisi': sinav_bilgisi,
            'olusturma_tarihi': datetime.now().strftime("%d.%m.%Y %H:%M"),
            'derslikler': []
        }
        
        for derslik_adi, derslik_plani in oturma_plani.items():
            formatted_derslik = {
                'derslik_adi': derslik_adi,
                'kapasite': derslik_plani['kapasite'],
                'enine_sira': derslik_plani['enine_sira'],
                'boyuna_sira': derslik_plani['boyuna_sira'],
                'oturma_yerleri': derslik_plani['oturma_yerleri'],
                'toplam_ogrenci': len(derslik_plani['oturma_yerleri'])
            }
            formatted_plan['derslikler'].append(formatted_derslik)
        
        return formatted_plan
    
    def export_to_pdf(self, oturma_plani, dosya_yolu):
        """Oturma planını PDF olarak dışa aktarır"""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib import colors
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            
            # Türkçe karakter desteği için font kaydet
            try:
                # Windows'ta Arial fontunu kullan
                pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
                pdfmetrics.registerFont(TTFont('Arial-Bold', 'arialbd.ttf'))
            except:
                # Font bulunamazsa varsayılan font kullan
                pass
            
            doc = SimpleDocTemplate(dosya_yolu, pagesize=A4)
            
            # Güvenli style oluşturma
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.lib.enums import TA_CENTER, TA_LEFT
            
            # Özel stiller oluştur
            title_style = ParagraphStyle(
                'CustomTitle',
                fontName='Arial-Bold',
                fontSize=16,
                alignment=TA_CENTER,
                spaceAfter=12
            )
            
            normal_style = ParagraphStyle(
                'CustomNormal',
                fontName='Arial',
                fontSize=12,
                alignment=TA_LEFT,
                spaceAfter=6
            )
            
            heading_style = ParagraphStyle(
                'CustomHeading',
                fontName='Arial-Bold',
                fontSize=14,
                alignment=TA_LEFT,
                spaceAfter=8
            )
            
            story = []
            
            # Başlık
            title = Paragraph("Oturma Planı", title_style)
            story.append(title)
            
            # Sınav bilgileri
            sinav_info = f"""
            <b>Ders:</b> {oturma_plani['sinav_bilgisi'].get('ad', '')}<br/>
            <b>Tarih:</b> {oturma_plani['sinav_bilgisi'].get('tarih', '')}<br/>
            <b>Saat:</b> {oturma_plani['sinav_bilgisi'].get('saat', '')}<br/>
            <b>Oluşturma Tarihi:</b> {oturma_plani['olusturma_tarihi']}
            """
            story.append(Paragraph(sinav_info, normal_style))
            story.append(Spacer(1, 20))
            
            # Her derslik için tablo oluştur
            for derslik in oturma_plani['derslikler']:
                # Derslik başlığı
                derslik_title = Paragraph(f"<b>Derslik: {derslik['derslik_adi']}</b>", heading_style)
                story.append(derslik_title)
                story.append(Spacer(1, 10))
                
                # Oturma tablosu
                table_data = [['Öğrenci No', 'Ad Soyad', 'Sıra', 'Sütun', 'Pozisyon']]
                
                for oturma_yeri in derslik['oturma_yerleri']:
                    table_data.append([
                        oturma_yeri['ogrenci_no'],
                        oturma_yeri['ad_soyad'],
                        str(oturma_yeri['sira']),
                        str(oturma_yeri['sutun']),
                        oturma_yeri['pozisyon']
                    ])
                
                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Arial-Bold'),
                    ('FONTNAME', (0, 1), (-1, -1), 'Arial'),
                    ('FONTSIZE', (0, 0), (-1, 0), 14),
                    ('FONTSIZE', (0, 1), (-1, -1), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(table)
                story.append(Spacer(1, 20))
            
            doc.build(story)
            return True, "PDF başarıyla oluşturuldu"
            
        except ImportError:
            return False, "PDF oluşturmak için reportlab kütüphanesi gerekli"
        except Exception as e:
            return False, f"PDF oluşturulurken hata: {str(e)}"
    
    def validate_seating_plan(self, oturma_plani):
        """Oturma planının geçerliliğini kontrol eder"""
        hatalar = []
        
        for derslik in oturma_plani['derslikler']:
            # Kapasite kontrolü
            if len(derslik['oturma_yerleri']) > derslik['kapasite']:
                hatalar.append(f"{derslik['derslik_adi']} dersliğinde kapasite aşıldı")
            
            # Pozisyon kontrolü
            pozisyonlar = set()
            for oturma_yeri in derslik['oturma_yerleri']:
                pozisyon = (oturma_yeri['sira'], oturma_yeri['sutun'])
                if pozisyon in pozisyonlar:
                    hatalar.append(f"{derslik['derslik_adi']} dersliğinde aynı pozisyonda birden fazla öğrenci")
                pozisyonlar.add(pozisyon)
        
        return len(hatalar) == 0, hatalar
