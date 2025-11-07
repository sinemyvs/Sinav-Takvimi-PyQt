# logic/error_handler.py

from typing import List, Dict, Tuple
from datetime import date, time


class ErrorHandler:
    def __init__(self):
        self.errors = []
        self.warnings = []
    
    def validate_schedule_constraints(self, constraints: Dict) -> Tuple[bool, List[str]]:
        """Sınav programı kısıtlarını doğrular"""
        errors = []
        
        # Tarih kontrolü
        if constraints.get('baslangic_tarihi') >= constraints.get('bitis_tarihi'):
            errors.append("Başlangıç tarihi bitiş tarihinden sonra olamaz!")
        
        # Geçmiş tarih kontrolü
        from datetime import date
        if constraints.get('baslangic_tarihi') < date.today():
            errors.append("Başlangıç tarihi geçmiş bir tarih olamaz!")
        
        # Sınav süresi kontrolü
        sinav_suresi = constraints.get('sinav_suresi', 75)
        if sinav_suresi < 15 or sinav_suresi > 300:
            errors.append("Sınav süresi 15-300 dakika arasında olmalıdır!")
        
        # Bekleme süresi kontrolü
        bekleme_suresi = constraints.get('bekleme_suresi', 15)
        if bekleme_suresi < 0 or bekleme_suresi > 120:
            errors.append("Bekleme süresi 0-120 dakika arasında olmalıdır!")
        
        return len(errors) == 0, errors
    
    def validate_course_selection(self, secili_dersler: List[Dict]) -> Tuple[bool, List[str]]:
        """Ders seçimini doğrular"""
        errors = []
        
        if not secili_dersler:
            errors.append("En az bir ders seçilmelidir!")
            return False, errors
        
        # Öğrenci sayısı kontrolü
        for ders in secili_dersler:
            if ders.get('ogrenci_sayisi', 0) <= 0:
                errors.append(f"[{ders.get('kod', 'Bilinmeyen')}] dersinde öğrenci bulunmuyor!")
        
        return len(errors) == 0, errors
    
    def validate_classroom_capacity(self, derslikler: List[Dict], secili_dersler: List[Dict]) -> Tuple[bool, List[str]]:
        """Derslik kapasitesini kontrol eder"""
        errors = []
        
        if not derslikler:
            errors.append("Sisteme hiç derslik kaydedilmemiş!")
            return False, errors
        
        # Toplam kapasite hesapla
        toplam_kapasite = sum(derslik.get('kapasite', 0) for derslik in derslikler)
        toplam_ogrenci = sum(ders.get('ogrenci_sayisi', 0) for ders in secili_dersler)
        
        if toplam_kapasite < toplam_ogrenci:
            errors.append(f"Toplam derslik kapasitesi ({toplam_kapasite}) yetersiz! Gerekli: {toplam_ogrenci}")
        
        # En büyük derslik kontrolü
        en_buyuk_derslik = max(derslikler, key=lambda x: x.get('kapasite', 0))
        en_buyuk_ders = max(secili_dersler, key=lambda x: x.get('ogrenci_sayisi', 0))
        
        if en_buyuk_derslik.get('kapasite', 0) < en_buyuk_ders.get('ogrenci_sayisi', 0):
            errors.append(f"En büyük derslik ({en_buyuk_derslik.get('ad', 'Bilinmeyen')}) "
                         f"en büyük ders ({en_buyuk_ders.get('kod', 'Bilinmeyen')}) için yetersiz!")
        
        return len(errors) == 0, errors
    
    def validate_student_conflicts(self, ders_ogrencileri: Dict, schedule: List[Dict]) -> Tuple[bool, List[str]]:
        """Öğrenci çakışmalarını kontrol eder"""
        errors = []
        warnings = []
        
        # Aynı gün ve saatteki sınavları kontrol et
        gun_saat_gruplari = {}
        for sinav in schedule:
            gun_saat = (sinav.get('tarih'), sinav.get('saat'))
            if gun_saat not in gun_saat_gruplari:
                gun_saat_gruplari[gun_saat] = []
            gun_saat_gruplari[gun_saat].append(sinav)
        
        # Her zaman dilimi için öğrenci çakışması kontrol et
        for gun_saat, sinavlar in gun_saat_gruplari.items():
            if len(sinavlar) > 1:
                # Bu zaman dilimindeki tüm öğrencileri topla
                tum_ogrenciler = set()
                for sinav in sinavlar:
                    ders_id = sinav.get('ders_id')
                    if ders_id in ders_ogrencileri:
                        tum_ogrenciler.update(ders_ogrencileri[ders_id])
                
                # Çakışan öğrencileri bul
                for i, sinav1 in enumerate(sinavlar):
                    for j, sinav2 in enumerate(sinavlar[i+1:], i+1):
                        ders1_ogrenciler = set(ders_ogrencileri.get(sinav1.get('ders_id'), []))
                        ders2_ogrenciler = set(ders_ogrencileri.get(sinav2.get('ders_id'), []))
                        
                        cakisan_ogrenciler = ders1_ogrenciler.intersection(ders2_ogrenciler)
                        if cakisan_ogrenciler:
                            errors.append(
                                f"Öğrenci çakışması: {sinav1.get('kod')} ve {sinav2.get('kod')} "
                                f"derslerinde {len(cakisan_ogrenciler)} öğrenci aynı saatte sınava girecek!"
                            )
        
        return len(errors) == 0, errors + warnings
    
    def validate_date_range(self, constraints: Dict) -> Tuple[bool, List[str]]:
        """Tarih aralığını kontrol eder"""
        errors = []
        
        baslangic = constraints.get('baslangic_tarihi')
        bitis = constraints.get('bitis_tarihi')
        
        if not baslangic or not bitis:
            errors.append("Başlangıç ve bitiş tarihleri belirtilmelidir!")
            return False, errors
        
        # Tarih aralığı çok kısa mı?
        gun_sayisi = (bitis - baslangic).days + 1
        if gun_sayisi < 3:
            errors.append("Sınav programı için en az 3 gün gerekli!")
        
        # Hafta sonu hariç tutulmuş mu?
        cumartesi_haric = constraints.get('cumartesi_haric', False)
        pazar_haric = constraints.get('pazar_haric', False)
        
        if cumartesi_haric and pazar_haric:
            # Hafta sonu hariç tutulmuş, yeterli gün var mı?
            gecerli_gunler = 0
            mevcut_tarih = baslangic
            while mevcut_tarih <= bitis:
                if mevcut_tarih.weekday() not in [5, 6]:  # Cumartesi ve Pazar değil
                    gecerli_gunler += 1
                mevcut_tarih = mevcut_tarih.replace(day=mevcut_tarih.day + 1)
            
            if gecerli_gunler < 2:
                errors.append("Hafta sonu hariç tutulduğunda en az 2 iş günü gerekli!")
        
        return len(errors) == 0, errors
    
    def get_schedule_quality_score(self, schedule: List[Dict], constraints: Dict) -> Tuple[int, List[str]]:
        """Sınav programının kalite skorunu hesaplar"""
        score = 100
        warnings = []
        
        # Gün dağılımı kontrolü
        gun_dagilimi = {}
        for sinav in schedule:
            tarih = sinav.get('tarih')
            if tarih not in gun_dagilimi:
                gun_dagilimi[tarih] = 0
            gun_dagilimi[tarih] += 1
        
        # Çok fazla sınav olan günler
        max_sinav_per_gun = max(gun_dagilimi.values()) if gun_dagilimi else 0
        if max_sinav_per_gun > 4:
            score -= 20
            warnings.append(f"Bazı günlerde çok fazla sınav var (max: {max_sinav_per_gun})")
        
        # Saat dağılımı kontrolü
        saat_dagilimi = {}
        for sinav in schedule:
            saat = sinav.get('saat')
            if saat not in saat_dagilimi:
                saat_dagilimi[saat] = 0
            saat_dagilimi[saat] += 1
        
        # Aynı saatte çok sınav
        max_sinav_per_saat = max(saat_dagilimi.values()) if saat_dagilimi else 0
        if max_sinav_per_saat > 2:
            score -= 15
            warnings.append(f"Bazı saatlerde çok fazla sınav var (max: {max_sinav_per_saat})")
        
        # Derslik kullanımı kontrolü
        derslik_kullanim = {}
        for sinav in schedule:
            derslikler = sinav.get('derslikler', '').split(', ')
            for derslik in derslikler:
                derslik = derslik.strip()
                if derslik not in derslik_kullanim:
                    derslik_kullanim[derslik] = 0
                derslik_kullanim[derslik] += 1
        
        # Çok kullanılan derslikler
        for derslik, kullanim in derslik_kullanim.items():
            if kullanim > 3:
                score -= 10
                warnings.append(f"{derslik} dersliği çok sık kullanılıyor ({kullanim} kez)")
        
        return max(0, score), warnings
    
    def format_error_message(self, errors: List[str], warnings: List[str] = None) -> str:
        """Hata ve uyarı mesajlarını formatlar"""
        if warnings is None:
            warnings = []
        
        message = ""
        
        if errors:
            message += "❌ HATALAR:\n"
            for i, error in enumerate(errors, 1):
                message += f"{i}. {error}\n"
            message += "\n"
        
        if warnings:
            message += "⚠️ UYARILAR:\n"
            for i, warning in enumerate(warnings, 1):
                message += f"{i}. {warning}\n"
        
        return message.strip()

