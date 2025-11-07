# Dinamik Sınav Takvimi Oluşturma Sistemi


Bu proje, üniversitelerdeki karmaşık sınav planlama ve oturma düzeni oluşturma süreçlerini otomatikleştirmek için Python (PyQt6) ile geliştirilmiş bir masaüstü uygulamasıdır.
![img.png](img.png)
![img_1.png](img_1.png)
![img_2.png](img_2.png)
![img_3.png](img_3.png)
![img_4.png](img_4.png)
![img_5.png](img_5.png)
![img_6.png](img_6.png)
## Proje Özeti

Üniversitelerde sınav takvimi hazırlama süreci, öğrenci çakışmaları, derslik kapasiteleri ve zaman kısıtları gibi birçok parametreyi içeren, hata yapmaya açık ve zaman alıcı bir iştir. Bu proje, bu süreci dijitalleştirerek bölüm koordinatörlerinin iş yükünü azaltmayı ve kaynakların (derslik, zaman) verimli kullanılmasını sağlamayı hedefler.

Uygulama, Excel dosyalarından öğrenci ve ders verilerini alıp, gelişmiş bir algoritma ile çakışmasız ve optimize edilmiş bir sınav programı oluşturur. Ayrıca, oluşturulan her sınav için özel kurallara dayalı oturma planları üretebilir ve bu planları PDF olarak dışa aktarabilir.

##  Temel Özellikler

### Yönetim ve Yetkilendirme
- **Rol Tabanlı Giriş Sistemi:** Admin ve Bölüm Koordinatörü olmak üzere iki farklı kullanıcı rolü.
- **Admin Paneli:** Tüm bölümlerin verilerini (derslik, ders, öğrenci) yönetme ve yeni kullanıcı (koordinatör) ekleme/silme yetkisi.
- **Koordinatör Paneli:** Sadece kendi bölümüne ait verileri yönetme ve sınav programı oluşturma yetkisi.

### Veri Yönetimi
- **Excel'den Veri Aktarımı:** Ders ve öğrenci listelerini `.xlsx` formatındaki dosyalardan sisteme kolayca aktarma.
- **Detaylı Hata Kontrolü:** Excel dosyası okunurken oluşan hataları (örn: hatalı format, eksik sütun) satır numarasıyla birlikte kullanıcıya bildirme.
- **Derslik Yönetimi (CRUD):** Bölüme ait derslikleri ekleme, düzenleme, silme ve oturma düzenini görsel olarak önizleme.

### Sınav Planlama (Scheduler)
- **Gelişmiş Kısıt Yönetimi:**
  - Sınava dahil edilecek dersleri seçme.
  - Sınav dönemi için tarih aralığı belirleme.
  - Hafta sonu (Cumartesi/Pazar) gibi günleri planlama dışı bırakma.
  - Varsayılan sınav süresi ve sınavlar arası minimum bekleme süresi belirleme.
  - Her ders için **istisnai (özel) sınav süresi** tanımlama.
- **Akıllı Optimizasyon Algoritması:**
  - **Öğrenci Çakışma Önleme:** Bir öğrencinin iki sınavı arasına belirlenen bekleme süresini koyarak çakışmayı engeller.
  - **Derslik Bölme:** Öğrenci sayısı derslik kapasitesini aştığında, sınavı birden fazla uygun dersliğe otomatik olarak böler.
  - **Dengeli Dağılım:** Aynı sınıfa ait (örn: 1. sınıf) sınavları tek bir güne yığmak yerine farklı günlere dağıtmaya çalışır.

### Oturma Planı (Seating Planner)
- **Özel Kural Tanımlama:** Her sınav için oturma planı oluşturmadan önce özel kurallar belirlenebilir:
  - Belirli öğrencileri **ön sıralara yerleştirme**.
  - Belirli iki öğrencinin **yan yana oturmamasını** sağlama.
- **Görsel Plan Oluşturma:** Her derslik için oturma düzenini bir ızgara (grid) yapısında görsel olarak sunar.
- **Hata ve Uyarı Raporlama:** Kapasite yetersizliği veya kural ihlali gibi durumları kullanıcıya bildirir.

### Raporlama
- **Excel'e Aktarma:** Oluşturulan haftalık/aylık sınav programını tek tıkla `.xlsx` dosyası olarak dışa aktarma.
- **PDF Olarak Kaydetme:** Her sınav için oluşturulan detaylı oturma planını (öğrenci no, ad-soyad ve yerleşim) `.pdf` dosyası olarak kaydetme.

##  Kullanılan Teknolojiler

- **Programlama Dili:** Python
- **Arayüz (GUI):** PyQt6
- **Veritabanı:** SQLite
- **Excel İşlemleri:** Pandas, OpenPyXL
- **PDF İşlemleri:** ReportLab

##  Kurulum ve Çalıştırma

Bu projeyi yerel makinenizde çalıştırmak için aşağıdaki adımları izleyin.

1.  **Depoyu Klonlayın:**
    ```bash
    git clone https://github.com/KULLANICI_ADINIZ/Dinamik-Sinav-Takvimi-PyQt.git
    cd Dinamik-Sinav-Takvimi-PyQt
    ```

2.  **Sanal Ortam Oluşturun ve Aktive Edin:**
    ```bash
    # Sanal ortamı oluştur
    python -m venv .venv
    # Windows için aktive et
    .\.venv\Scripts\activate
    ```

3.  **Gerekli Kütüphaneleri Yükleyin:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Uygulamayı Çalıştırın:**
    ```bash
    python main.py
    ```

**Varsayılan Giriş Bilgileri:**
- **Admin:**
  - E-posta: `admin@kocaeli.edu.tr`
  - Şifre: `admin123`
- **Bölüm Koordinatörü (Bilgisayar Müh.):**
  - E-posta: `bm.koord@kocaeli.edu.tr`
  - Şifre: `koord123`

## 📂 Proje Yapısı

```
Dinamik-Sinav-Takvimi-PyQt/
│
├── database/
│   └── database_manager.py     # Veritabanı oluşturma, sorgulama ve yönetimi
│
├── gui/
│   ├── admin_main_window.py      # Admin ana paneli arayüzü
│   ├── coordinator_main_window.py # Koordinatör ana paneli arayüzü
│   ├── login_window.py           # Giriş ekranı arayüzü
│   ├── seating_plan_window.py    # Oturma planı gösterme arayüzü
│   └── seating_rules_dialog.py   # Oturma planı kuralları diyalog arayüzü
│
├── logic/
│   ├── auth.py                   # Kullanıcı kimlik doğrulama mantığı
│   ├── data_importer.py          # Excel'den veri okuma ve işleme mantığı
│   ├── scheduler.py              # Sınav programı oluşturma algoritması
│   └── seating_planner.py        # Oturma planı oluşturma algoritması
│
├── main.py                       # Uygulamanın başlangıç noktası
├── requirements.txt              # Gerekli Python kütüphaneleri
└── README.md                     # Bu dosya
```

---
*Proje Sahibi: Sinem Yavaş*