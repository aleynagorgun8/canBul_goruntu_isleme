import vektor_araclari

# Bilgisayarındaki o test ettiğin kedi/köpek fotoğrafının yolunu buraya yaz
TEST_RESMI = r"kayipkopek.jpeg"

print("🔍 Yapay zeka çalıştırılıyor, lütfen bekle...")
vektor = vektor_araclari.resimden_vektor_olustur(TEST_RESMI)

if vektor:
    print(f"\n📏 Vektörün Uzunluğu: {len(vektor)} (4096 olmalı)")
    print(f"🔢 İlk 5 Sayı: {vektor[:5]}")
    
    # Bütün sayılar gerçekten sıfır mı diye kontrol ediyoruz
    if all(v == 0.0 for v in vektor):
        print("❌ KRİTİK HATA: Yapay zeka sadece SIFIR üretiyor! (Muhtemelen 'skip' ayarı kaydedilmedi)")
    else:
        print("✅ BAŞARILI: Vektör gerçek sayılarla dolu! (Sorun veritabanı kayıt aşamasında)")
else:
    print("❌ HATA: Vektör hiç oluşturulamadı (None döndü).")