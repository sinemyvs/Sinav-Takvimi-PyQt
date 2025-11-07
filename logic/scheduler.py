# Sınav programı oluşturma sınıfı
# Dersleri tarih ve saate göre planlar

from datetime import date, timedelta, time
from typing import List, Dict, Set, Tuple, Optional

class Scheduler:
    def __init__(self, secili_dersler, derslikler, ders_ogrencileri, constraints):
        self.dersler = sorted(secili_dersler, key=lambda x: x['ogrenci_sayisi'], reverse=True)
        self.derslikler = sorted(derslikler, key=lambda x: x['kapasite'], reverse=True)
        self.ders_ogrencileri = ders_ogrencileri
        self.constraints = constraints
        self.takvim = {}  # {tarih: {saat_slotu: [atanan_ders], ...}}
        self.atanamayan_dersler = []
        self.sinav_suresi = constraints.get('sinav_suresi', 75)  # dakika
        self.bekleme_suresi = constraints.get('bekleme_suresi', 15)  # dakika
        self.ayni_zamanda_sinav_yok = constraints.get('ayni_zamanda_sinav_yok', False)

    def create_schedule(self):
        # Sınav programını oluştur
        self._initialize_time_slots()
        
        # Her dersi sırayla planla
        for ders in self.dersler:
            self._assign_course_flexible(ders)
        
        return self._format_results()

    def _assign_course_flexible(self, ders):
        # Dersi uygun bir yere yerleştirmeye çalış
        atanabildi = False
        
        # Tüm günleri kontrol et
        for gun in sorted(self.takvim.keys()):
            if atanabildi:
                break
            # Tüm saatleri kontrol et
            for saat in sorted(self.takvim[gun].keys()):
                if self._can_assign_course(ders, gun, saat):
                    self._assign_course_to_slot(ders, gun, saat)
                    atanabildi = True
                    break
        
        if not atanabildi:
            # Atanamadı, hata mesajı ekle
            hata_nedeni = self._analyze_assignment_failure(ders)
            self.atanamayan_dersler.append(f"[{ders['kod']}] {ders['ad']} - {hata_nedeni}")

    def _analyze_assignment_failure(self, ders):
        """Ders atanamama nedenini analiz eder"""
        # Toplam kapasite kontrolü
        toplam_kapasite = sum(derslik['kapasite'] for derslik in self.derslikler) if self.derslikler else 0
        if ders['ogrenci_sayisi'] > toplam_kapasite:
            return f"Toplam kapasite yetersiz (Gerekli: {ders['ogrenci_sayisi']}, Toplam: {toplam_kapasite})"
        
        # Tek derslik kapasitesi kontrolü
        max_tek_derslik = max(derslik['kapasite'] for derslik in self.derslikler) if self.derslikler else 0
        if ders['ogrenci_sayisi'] > max_tek_derslik:
            return f"Tek derslik yetersiz, birden fazla derslik gerekli (Gerekli: {ders['ogrenci_sayisi']}, En büyük: {max_tek_derslik})"
        
        # Öğrenci çakışması kontrolü
        if self.ayni_zamanda_sinav_yok:
            return "Aynı zamanda sınav yapılmaması kısıtı aktif"
        
        # Genel neden
        return "Uygun zaman slotu bulunamadı"

    def _group_courses_by_class(self):
        """Dersleri sınıflarına göre gruplar"""
        sinif_gruplari = {}
        for ders in self.dersler:
            sinif = ders.get('sinif', 1)  # Varsayılan 1. sınıf
            if sinif not in sinif_gruplari:
                sinif_gruplari[sinif] = []
            sinif_gruplari[sinif].append(ders)
        return sinif_gruplari

    def _schedule_class_courses(self, dersler, sinif):
        """Belirli bir sınıfın derslerini planlar"""
        # Sınıfın derslerini farklı günlere dağıt
        gunler = list(self.takvim.keys())
        random.shuffle(gunler)  # Rastgele dağıtım için
        
        ders_per_gun = max(1, len(dersler) // len(gunler))
        if len(dersler) % len(gunler) != 0:
            ders_per_gun += 1
        
        gun_index = 0
        for i, ders in enumerate(dersler):
            if i > 0 and i % ders_per_gun == 0:
                gun_index = (gun_index + 1) % len(gunler)
            
            gun = gunler[gun_index]
            self._assign_course_to_day(ders, gun)

    def _assign_course_to_day(self, ders, gun):
        """Bir dersi belirli bir güne atar"""
        atanabildi = False
        
        # Mevcut zaman slotlarını dene
        for saat in sorted(self.takvim[gun].keys()):
            if self._can_assign_course(ders, gun, saat):
                self._assign_course_to_slot(ders, gun, saat)
                atanabildi = True
                break
        
        if not atanabildi:
            # Tüm günleri dene
            for diger_gun in self.takvim.keys():
                if diger_gun == gun:
                    continue
                for saat in sorted(self.takvim[diger_gun].keys()):
                    if self._can_assign_course(ders, diger_gun, saat):
                        self._assign_course_to_slot(ders, diger_gun, saat)
                        atanabildi = True
                        break
                if atanabildi:
                    break
        
        if not atanabildi:
            self.atanamayan_dersler.append(f"[{ders['kod']}] {ders['ad']} - Uygun slot bulunamadı")

    def _can_assign_course(self, ders, gun, saat):
        """Bir dersin belirli gün ve saate atanıp atanamayacağını kontrol eder"""
        # Aynı zamanda sınav yok kısıtı aktif mi?
        if self.ayni_zamanda_sinav_yok and self.takvim[gun][saat]:
            return False
        
        # Öğrenci çakışması var mı?
        if self._has_student_conflict(ders['id'], gun, saat):
            return False
        
        # Kapasite yeterli mi?
        if not self._has_sufficient_capacity(ders['ogrenci_sayisi'], gun, saat):
            return False
        
        return True

    def _has_student_conflict(self, ders_id, gun, saat):
        """Öğrenci çakışması kontrolü"""
        yeni_ogrenciler = self.ders_ogrencileri.get(ders_id, set())
        
        for mevcut_ders in self.takvim[gun][saat]:
            mevcut_ogrenciler = self.ders_ogrencileri.get(mevcut_ders['id'], set())
            if not yeni_ogrenciler.isdisjoint(mevcut_ogrenciler):
                return True
        return False

    def _has_sufficient_capacity(self, required_capacity, gun, saat):
        """Kapasite yeterliliği kontrolü - birden fazla derslik birleştirme destekli"""
        # Mevcut slot'ta kullanılan kapasiteyi hesapla
        kullanilan_kapasite = 0
        for ders in self.takvim[gun][saat]:
            kullanilan_kapasite += ders.get('ogrenci_sayisi', 0)
        
        # Eğer slot boşsa, birden fazla derslik birleştirilebilir mi kontrol et
        if not self.takvim[gun][saat]:
            # Tek derslik yeterli mi?
            if any(derslik['kapasite'] >= required_capacity for derslik in self.derslikler):
                return True
            # Birden fazla derslik birleştirilebilir mi?
            toplam_kapasite = sum(derslik['kapasite'] for derslik in self.derslikler)
            return toplam_kapasite >= required_capacity
        
        # Slot doluysa, kalan kapasite yeterli mi?
        toplam_kapasite = sum(derslik['kapasite'] for derslik in self.derslikler)
        return (toplam_kapasite - kullanilan_kapasite) >= required_capacity

    def _assign_course_to_slot(self, ders, gun, saat):
        """Bir dersi belirli slot'a atar"""
        atanan_derslikler = self._find_suitable_classrooms(ders['ogrenci_sayisi'])
        if atanan_derslikler:
            ders_bilgisi = {
                'id': ders['id'],
                'kod': ders['kod'],
                'ad': ders['ad'],
                'ogrenci_sayisi': ders['ogrenci_sayisi'],
                'derslikler': atanan_derslikler,
                'sinav_suresi': self.sinav_suresi,
                'bekleme_suresi': self.bekleme_suresi
            }
            self.takvim[gun][saat].append(ders_bilgisi)

    def _initialize_time_slots(self):
        """Verilen tarih aralığı ve kısıtlara göre boş zaman slotları oluşturur."""
        gecerli_gunler = []
        mevcut_tarih = self.constraints['baslangic_tarihi']
        
        while mevcut_tarih <= self.constraints['bitis_tarihi']:
            # Hafta sonu kontrolü
            if (mevcut_tarih.weekday() == 5 and self.constraints.get('cumartesi_haric', False)) or \
               (mevcut_tarih.weekday() == 6 and self.constraints.get('pazar_haric', False)):
                pass
            else:
                gecerli_gunler.append(mevcut_tarih)
            mevcut_tarih += timedelta(days=1)

        # Gelişmiş zaman slotları - daha esnek saatler
        saat_slotlari = [
            time(9, 0),   # 09:00
            time(11, 0),  # 11:00  
            time(13, 30), # 13:30
            time(15, 30), # 15:30
            time(17, 30)  # 17:30
        ]
        
        for gun in gecerli_gunler:
            self.takvim[gun] = {saat: [] for saat in saat_slotlari}

    def _find_suitable_classrooms(self, required_capacity):
        """Gerekli kapasiteyi karşılayan derslikleri bulur - birden fazla derslik birleştirme destekli"""
        # Tek derslik yeterli mi?
        for derslik in self.derslikler:
            if derslik['kapasite'] >= required_capacity:
                return [derslik['ad']]
        
        # Birden fazla derslik gerekli mi?
        kullanilabilir_derslikler = [d for d in self.derslikler if d['kapasite'] > 0]
        kullanilabilir_derslikler.sort(key=lambda x: x['kapasite'], reverse=True)
        
        toplam_kapasite = 0
        secilen_derslikler = []
        
        for derslik in kullanilabilir_derslikler:
            secilen_derslikler.append(derslik['ad'])
            toplam_kapasite += derslik['kapasite']
            if toplam_kapasite >= required_capacity:
                return secilen_derslikler
        
        # Eğer toplam kapasite yeterliyse, tüm derslikleri kullan
        toplam_mevcut_kapasite = sum(derslik['kapasite'] for derslik in self.derslikler)
        if toplam_mevcut_kapasite >= required_capacity:
            return [derslik['ad'] for derslik in self.derslikler]
        
        # Hiçbir çözüm yok
        return None

    def _format_results(self):
        """Takvim verisini arayüzde gösterilecek formata çevirir"""
        results = []
        for gun, slots in sorted(self.takvim.items()):
            for saat, dersler in sorted(slots.items()):
                for ders in dersler:
                    results.append({
                        "tarih": gun.strftime("%d.%m.%Y"),
                        "saat": saat.strftime("%H:%M"),
                        "kod": ders['kod'],
                        "ad": ders['ad'],
                        "derslikler": ', '.join(ders['derslikler']),
                        "ogrenci_sayisi": ders['ogrenci_sayisi'],
                        "sinav_suresi": ders['sinav_suresi'],
                        "ders_id": ders['id']
                    })
        return results, self.atanamayan_dersler

    def get_schedule_for_excel(self):
        """Excel çıktısı için formatlanmış veri döndürür"""
        excel_data = []
        for gun, slots in sorted(self.takvim.items()):
            for saat, dersler in sorted(slots.items()):
                for ders in dersler:
                    excel_data.append({
                        "Tarih": gun.strftime("%d.%m.%Y"),
                        "Sınav Saati": saat.strftime("%H:%M"),
                        "Ders Adı": ders['ad'],
                        "Ders Kodu": ders['kod'],
                        "Öğretim Elemanı": ders.get('ogretim_elemani', 'Belirtilmemiş'),
                        "Derslik": ', '.join(ders['derslikler']),
                        "Öğrenci Sayısı": ders['ogrenci_sayisi'],
                        "Sınav Süresi": f"{ders['sinav_suresi']} dk"
                    })
        return excel_data