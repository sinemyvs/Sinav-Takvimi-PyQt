# Veritabanı işlemleri için sınıf
# SQLite veritabanı ile çalışır

import sqlite3, os

class DatabaseManager:
    def __init__(self, db_name="sinav_sistemi.db"):
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', db_name)
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self._create_initial_tables()

    def _create_initial_tables(self):
        # Veritabanı tablolarını oluştur
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS Kullanicilar (id INTEGER PRIMARY KEY, eposta TEXT UNIQUE NOT NULL, sifre TEXT NOT NULL, rol TEXT NOT NULL, bolum_id INTEGER, FOREIGN KEY (bolum_id) REFERENCES Bolumler(id))")
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS Bolumler (id INTEGER PRIMARY KEY, bolum_adi TEXT UNIQUE NOT NULL)")
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS Derslikler (id INTEGER PRIMARY KEY, derslik_kodu TEXT NOT NULL, derslik_adi TEXT NOT NULL, kapasite INTEGER NOT NULL, enine_sira INTEGER NOT NULL, boyuna_sira INTEGER NOT NULL, sira_yapisi INTEGER NOT NULL, bolum_id INTEGER NOT NULL, FOREIGN KEY (bolum_id) REFERENCES Bolumler(id))")
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS Dersler (id INTEGER PRIMARY KEY, ders_kodu TEXT NOT NULL, ders_adi TEXT NOT NULL, ogretim_elemani TEXT, sinif INTEGER NOT NULL, yapisi TEXT NOT NULL, bolum_id INTEGER NOT NULL, FOREIGN KEY (bolum_id) REFERENCES Bolumler(id))")
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS Ogrenciler (ogrenci_no TEXT PRIMARY KEY, ad_soyad TEXT NOT NULL, sinif INTEGER NOT NULL, bolum_id INTEGER NOT NULL, FOREIGN KEY (bolum_id) REFERENCES Bolumler(id))")
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS Ogrenci_Dersleri (ogrenci_no TEXT NOT NULL, ders_id INTEGER NOT NULL, PRIMARY KEY (ogrenci_no, ders_id), FOREIGN KEY (ogrenci_no) REFERENCES Ogrenciler(ogrenci_no), FOREIGN KEY (ders_id) REFERENCES Dersler(id))")
        self.cursor.execute(
            "CREATE TABLE IF NOT EXISTS OgrenciDersLinkleri (id INTEGER PRIMARY KEY, ogrenci_id INTEGER NOT NULL, ders_id INTEGER NOT NULL, FOREIGN KEY (ogrenci_id) REFERENCES Ogrenciler(ogrenci_no), FOREIGN KEY (ders_id) REFERENCES Dersler(id))")
        self.conn.commit()
        self._initialize_default_data()

    def _initialize_default_data(self):
        try:
            bolumler = ['Bilgisayar Müh.', 'Yazılım Müh.', 'Elektrik Müh.', 'Elektronik Müh.', 'İnşaat Müh.']
            [self.cursor.execute("INSERT OR IGNORE INTO Bolumler (bolum_adi) VALUES (?)", (b,)) for b in bolumler]
            self.cursor.execute("INSERT OR IGNORE INTO Kullanicilar (eposta, sifre, rol) VALUES (?, ?, ?)",
                                ('admin@kocaeli.edu.tr', 'admin123', 'Admin'))
            self.cursor.execute("INSERT OR IGNORE INTO Kullanicilar (eposta, sifre, rol, bolum_id) VALUES (?, ?, ?, ?)",
                                ('bm.koord@kocaeli.edu.tr', 'koord123', 'Bölüm Koordinatörü', 1))
            self.conn.commit()
        except sqlite3.Error as e:
            pass

    def check_credentials(self, email, password):
        self.cursor.execute("SELECT rol, bolum_id FROM Kullanicilar WHERE eposta = ? AND sifre = ?",
                            (email, password)); return self.cursor.fetchone()

    def get_bolum_adi_by_id(self, bolum_id):
        self.cursor.execute("SELECT bolum_adi FROM Bolumler WHERE id = ?",
                            (bolum_id,)); r = self.cursor.fetchone(); return r[0] if r else ""

    def get_derslikler_by_bolum(self, bolum_id):
        self.cursor.execute("SELECT id, derslik_kodu, derslik_adi, kapasite FROM Derslikler WHERE bolum_id = ?",
                            (bolum_id,)); return self.cursor.fetchall()

    def add_derslik(self, data):
        try:
            self.cursor.execute(
                "INSERT INTO Derslikler (derslik_kodu, derslik_adi, kapasite, enine_sira, boyuna_sira, sira_yapisi, bolum_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                data); self.conn.commit(); return True
        except:
            return False

    def delete_derslik(self, derslik_id):
        try:
            self.cursor.execute("DELETE FROM Derslikler WHERE id = ?", (derslik_id,)); self.conn.commit(); return True
        except:
            return False

    def delete_dersler_by_bolum(self, bolum_id):
        try:
            self.cursor.execute("DELETE FROM Dersler WHERE bolum_id = ?", (bolum_id,)); self.conn.commit(); return True
        except:
            return False

    def add_dersler_bulk(self, dersler_listesi):
        try:
            self.cursor.executemany(
                "INSERT INTO Dersler (ders_kodu, ders_adi, ogretim_elemani, sinif, yapisi, bolum_id) VALUES (?, ?, ?, ?, ?, ?)",
                dersler_listesi); self.conn.commit(); return True
        except:
            return False

    def get_dersler_by_bolum(self, bolum_id):
        self.cursor.execute(
            "SELECT ders_kodu, ders_adi, ogretim_elemani, sinif, yapisi FROM Dersler WHERE bolum_id = ?",
            (bolum_id,)); return self.cursor.fetchall()

    def clear_ogrenci_data_by_bolum(self, bolum_id):
        try:
            self.cursor.execute(
                "DELETE FROM Ogrenci_Dersleri WHERE ogrenci_no IN (SELECT ogrenci_no FROM Ogrenciler WHERE bolum_id = ?)",
                (bolum_id,)); self.cursor.execute("DELETE FROM Ogrenciler WHERE bolum_id = ?",
                                                  (bolum_id,)); self.conn.commit(); return True
        except:
            return False

    def add_ogrenciler_bulk(self, ogrenciler_listesi):
        try:
            self.cursor.executemany(
                "INSERT OR IGNORE INTO Ogrenciler (ogrenci_no, ad_soyad, sinif, bolum_id) VALUES (?, ?, ?, ?)",
                ogrenciler_listesi); self.conn.commit(); return True
        except:
            return False

    def update_or_insert_ogrenciler_bulk(self, ogrenciler_listesi):
        """Öğrencileri güncelle veya ekle. Mevcut öğrenci varsa güncelle, yoksa ekle."""
        try:
            for ogrenci_no, ad_soyad, sinif, bolum_id in ogrenciler_listesi:
                # Önce mevcut öğrenciyi kontrol et
                self.cursor.execute("SELECT ogrenci_no FROM Ogrenciler WHERE ogrenci_no = ? AND bolum_id = ?", 
                                  (ogrenci_no, bolum_id))
                existing = self.cursor.fetchone()
                
                if existing:
                    # Mevcut öğrenciyi güncelle
                    self.cursor.execute(
                        "UPDATE Ogrenciler SET ad_soyad = ?, sinif = ? WHERE ogrenci_no = ? AND bolum_id = ?",
                        (ad_soyad, sinif, ogrenci_no, bolum_id)
                    )
                else:
                    # Yeni öğrenci ekle
                    self.cursor.execute(
                        "INSERT INTO Ogrenciler (ogrenci_no, ad_soyad, sinif, bolum_id) VALUES (?, ?, ?, ?)",
                        (ogrenci_no, ad_soyad, sinif, bolum_id)
                    )
            self.conn.commit()
            return True
        except Exception as e:
            pass
            return False

    def update_or_insert_ogrenci_ders_links_bulk(self, link_listesi):
        """Öğrenci-ders ilişkilerini güncelle veya ekle."""
        try:
            for ogrenci_no, ders_id in link_listesi:
                # Mevcut ilişkiyi kontrol et
                self.cursor.execute("SELECT ogrenci_no FROM Ogrenci_Dersleri WHERE ogrenci_no = ? AND ders_id = ?", 
                                  (ogrenci_no, ders_id))
                existing = self.cursor.fetchone()
                
                if not existing:
                    # Yeni ilişki ekle
                    self.cursor.execute(
                        "INSERT INTO Ogrenci_Dersleri (ogrenci_no, ders_id) VALUES (?, ?)",
                        (ogrenci_no, ders_id)
                    )
            self.conn.commit()
            return True
        except Exception as e:
            pass
            return False

    def get_ders_id_map_by_bolum(self, bolum_id):
        self.cursor.execute("SELECT ders_kodu, id FROM Dersler WHERE bolum_id = ?", (bolum_id,));
        return {k: v for k, v in self.cursor.fetchall()}

    def link_ogrenciler_to_dersler_bulk(self, link_listesi):
        try:
            self.cursor.executemany("INSERT OR IGNORE INTO Ogrenci_Dersleri (ogrenci_no, ders_id) VALUES (?, ?)",
                                    link_listesi); self.conn.commit(); return True
        except:
            return False

    def get_ogrenci_sayisi_by_bolum(self, bolum_id):
        self.cursor.execute("SELECT COUNT(ogrenci_no) FROM Ogrenciler WHERE bolum_id = ?", (bolum_id,));
        r = self.cursor.fetchone();
        return r[0] if r else 0

    def get_dersler_for_combobox(self, bolum_id):
        self.cursor.execute("SELECT id, ders_adi FROM Dersler WHERE bolum_id = ? ORDER BY ders_adi", (bolum_id,));
        return self.cursor.fetchall()

    def get_student_info_by_no(self, ogrenci_no):
        self.cursor.execute(
            "SELECT o.ad_soyad, d.ders_kodu, d.ders_adi FROM Ogrenciler o JOIN Ogrenci_Dersleri od ON o.ogrenci_no = od.ogrenci_no JOIN Dersler d ON od.ders_id = d.id WHERE o.ogrenci_no = ?",
            (ogrenci_no,));
        return self.cursor.fetchall()

    def get_students_by_ders_id(self, ders_id):
        self.cursor.execute(
            "SELECT o.ogrenci_no, o.ad_soyad FROM Ogrenciler o JOIN Ogrenci_Dersleri od ON o.ogrenci_no = od.ogrenci_no WHERE od.ders_id = ? ORDER BY o.ad_soyad",
            (ders_id,));
        return self.cursor.fetchall()

    def get_ders_ve_ogrenci_sayilari(self, bolum_id):
        self.cursor.execute(
            "SELECT d.id, d.ders_kodu, d.ders_adi, d.sinif, COUNT(od.ogrenci_no) FROM Dersler d LEFT JOIN Ogrenci_Dersleri od ON d.id = od.ders_id WHERE d.bolum_id = ? GROUP BY d.id ORDER BY d.sinif, d.ders_kodu",
            (bolum_id,)); return self.cursor.fetchall()

    def get_all_derslikler_by_bolum(self, bolum_id):
        self.cursor.execute(
            "SELECT id, derslik_adi, kapasite, enine_sira, boyuna_sira FROM Derslikler WHERE bolum_id = ? ORDER BY kapasite DESC",
            (bolum_id,)); return self.cursor.fetchall()

    def get_all_dersler_by_bolum(self, bolum_id):
        """Bir bölüme ait tüm dersleri listeler."""
        query = "SELECT id, ders_kodu, ders_adi FROM Dersler WHERE bolum_id = ? ORDER BY ders_kodu"
        self.cursor.execute(query, (bolum_id,))
        return self.cursor.fetchall()

    def get_ogrenciler_by_ders_ids(self, ders_ids):
        if not ders_ids: return {}
        placeholders = ','.join('?' for _ in ders_ids)
        query = f"SELECT ders_id, ogrenci_no FROM Ogrenci_Dersleri WHERE ders_id IN ({placeholders})"
        self.cursor.execute(query, ders_ids)
        ders_ogrencileri = {}
        for ders_id, ogrenci_no in self.cursor.fetchall():
            if ders_id not in ders_ogrencileri: ders_ogrencileri[ders_id] = set()
            ders_ogrencileri[ders_id].add(ogrenci_no)
        return ders_ogrencileri

    def get_ogrenci_listesi_by_ders_id(self, ders_id):
        self.cursor.execute(
            "SELECT o.ogrenci_no, o.ad_soyad FROM Ogrenciler o JOIN Ogrenci_Dersleri od ON o.ogrenci_no = od.ogrenci_no WHERE od.ders_id = ? ORDER BY o.ad_soyad",
            (ders_id,)); return self.cursor.fetchall()

    def get_all_users(self):
        """Tüm kullanıcıları (Admin ve Koordinatör) listeler."""
        query = """
                SELECT u.id, u.eposta, u.rol, b.bolum_adi
                FROM Kullanicilar u
                         LEFT JOIN Bolumler b ON u.bolum_id = b.id
                ORDER BY u.id \
                """
        self.cursor.execute(query)
        return self.cursor.fetchall()

    def get_all_bolumler(self):
        """Tüm bölümleri ID ve ad olarak listeler."""
        self.cursor.execute("SELECT id, bolum_adi FROM Bolumler ORDER BY bolum_adi")
        return self.cursor.fetchall()

    def add_user(self, eposta, sifre, rol, bolum_id):
        """Sisteme yeni bir kullanıcı ekler."""
        # Eğer rol Admin ise bolum_id NULL olmalı
        if rol == 'Admin':
            bolum_id = None

        try:
            self.cursor.execute("INSERT INTO Kullanicilar (eposta, sifre, rol, bolum_id) VALUES (?, ?, ?, ?)",
                                (eposta, sifre, rol, bolum_id))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:  # eposta UNIQUE olduğu için
            return "Bu e-posta adresi zaten kullanımda."
        except Exception as e:
            return str(e)

    def delete_user(self, user_id):
        """Verilen ID'ye sahip kullanıcıyı siler."""
        # Güvenlik önlemi: ID'si 1 olan ana adminin silinmesini engelle
        if user_id == 1:
            return False

        try:
            self.cursor.execute("DELETE FROM Kullanicilar WHERE id = ?", (user_id,))
            self.conn.commit()
            return True
        except Exception as e:
            pass
            return False

    def get_derslik_details_by_name(self, derslik_adi, bolum_id):
        """Derslik adına göre sıra ve sütun bilgilerini döndürür."""
        query = "SELECT enine_sira, boyuna_sira FROM Derslikler WHERE derslik_adi = ? AND bolum_id = ?"
        self.cursor.execute(query, (derslik_adi, bolum_id))
        return self.cursor.fetchone()

    def get_all_ogrenciler_by_bolum(self, bolum_id):
        """Bir bölüme ait tüm öğrencileri listeler."""
        query = "SELECT ogrenci_no, ad_soyad, sinif FROM Ogrenciler WHERE bolum_id = ? ORDER BY ad_soyad"
        self.cursor.execute(query, (bolum_id,))
        return self.cursor.fetchall()

    def get_derslik_by_id(self, derslik_id):
        """ID'ye göre derslik bilgilerini getirir."""
        query = "SELECT id, derslik_kodu, derslik_adi, kapasite, enine_sira, boyuna_sira, sira_yapisi FROM Derslikler WHERE id = ?"
        self.cursor.execute(query, (derslik_id,))
        return self.cursor.fetchone()

    def get_derslik_by_id_and_bolum(self, derslik_id, bolum_id):
        """ID ve bölüm ID'sine göre derslik bilgilerini getirir."""
        query = "SELECT id, derslik_kodu, derslik_adi, kapasite, enine_sira, boyuna_sira, sira_yapisi FROM Derslikler WHERE id = ? AND bolum_id = ?"
        self.cursor.execute(query, (derslik_id, bolum_id))
        return self.cursor.fetchone()

    def get_derslik_by_kodu(self, derslik_kodu, bolum_id):
        """Derslik koduna göre derslik bilgilerini getirir."""
        query = "SELECT id, derslik_kodu, derslik_adi, kapasite, enine_sira, boyuna_sira, sira_yapisi FROM Derslikler WHERE derslik_kodu = ? AND bolum_id = ?"
        self.cursor.execute(query, (derslik_kodu, bolum_id))
        return self.cursor.fetchone()

    def get_ogrenci_by_no(self, ogrenci_no, bolum_id):
        """Öğrenci numarasına göre öğrenci bilgilerini getirir."""
        query = "SELECT ogrenci_no, ad_soyad, sinif FROM Ogrenciler WHERE ogrenci_no = ? AND bolum_id = ?"
        self.cursor.execute(query, (ogrenci_no, bolum_id))
        return self.cursor.fetchone()

    def get_ogrenci_dersleri(self, ogrenci_no, bolum_id):
        """Öğrencinin aldığı dersleri getirir."""
        query = """
        SELECT d.ders_kodu, d.ders_adi 
        FROM Ogrenci_Dersleri od
        JOIN Dersler d ON od.ders_id = d.id
        JOIN Ogrenciler o ON od.ogrenci_no = o.ogrenci_no
        WHERE o.ogrenci_no = ? AND o.bolum_id = ?
        ORDER BY d.ders_kodu
        """
        self.cursor.execute(query, (ogrenci_no, bolum_id))
        return self.cursor.fetchall()

    def get_ders_ogrencileri(self, ders_id, bolum_id):
        """Dersi alan öğrencileri getirir."""
        query = """
        SELECT o.ogrenci_no, o.ad_soyad
        FROM Ogrenci_Dersleri od
        JOIN Ogrenciler o ON od.ogrenci_no = o.ogrenci_no
        WHERE od.ders_id = ? AND o.bolum_id = ?
        ORDER BY o.ogrenci_no
        """
        self.cursor.execute(query, (ders_id, bolum_id))
        return self.cursor.fetchall()

    def update_derslik(self, derslik_id, derslik_kodu, derslik_adi, kapasite, enine_sira, boyuna_sira, sira_yapisi):
        """Derslik bilgilerini günceller."""
        try:
            query = """UPDATE Derslikler SET 
                       derslik_kodu = ?, derslik_adi = ?, kapasite = ?, 
                       enine_sira = ?, boyuna_sira = ?, sira_yapisi = ? 
                       WHERE id = ?"""
            self.cursor.execute(query, (derslik_kodu, derslik_adi, kapasite, enine_sira, boyuna_sira, sira_yapisi, derslik_id))
            self.conn.commit()
            return True
        except Exception as e:
            pass
            return False

    def create_ogrenci_listesi_tab(self, tab):
        self.ogrenci_dosya_yolu_label, layout = self.create_file_upload_tab(tab, self.select_ogrenci_listesi_file,
                                                                            self.upload_ogrenci_listesi)


    def close(self):
        self.conn.close()