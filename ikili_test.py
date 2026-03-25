import numpy as np
import vektor_araclari

# --- AYARLAR: Kıyaslanacak iki fotoğrafın yollarını buraya yaz ---
RESIM_1 = r"C:\Users\gorgu\OneDrive\Masaüstü\Bulut1.jpeg"
RESIM_2 = r"C:\Users\gorgu\OneDrive\Masaüstü\Bulut2.jpeg"

def fotograflari_kiyasla(yol1, yol2):
    print("Yapay Zeka Testi Başlıyor...")
    print(f"1. Fotoğraf analiz ediliyor...")
    vektor1 = vektor_araclari.resimden_vektor_olustur(yol1)
    
    print(f"2. Fotoğraf analiz ediliyor...")
    vektor2 = vektor_araclari.resimden_vektor_olustur(yol2)
    
    # Eğer fotoğraflardan biri bozuksa veya okunamadıysa uyarı ver
    if vektor1 is None or vektor2 is None:
        print("❌ HATA: Fotoğraflardan birinin biyometrik haritası çıkarılamadı!")
        return

    # --- MATEMATİKSEL KIYASLAMA (Kosinüs Benzerliği) ---
    # Vektörlerimiz önceden L2 ile normalize edildiği için, 
    # iki vektörün 'Dot Product' (Nokta Çarpımı) bize direkt Kosinüs Benzerliğini verir.
    benzerlik_orani = np.dot(vektor1, vektor2)
    yuzde = round(benzerlik_orani * 100, 2)
    
    print("\n" + "="*50)
    print(f"İKİ FOTOĞRAF ARASINDAKİ BENZERLİK: %{yuzde}")
    print("="*50)
    
    # Threshold (Eşik) değerimize göre karar verelim (Bizim sistemde %60 sınır)
    if yuzde >= 60.0:
        print("✅ SONUÇ: Bu fotoğraflar BÜYÜK İHTİMALLE AYNI hayvana ait!")
    else:
        print("❌ SONUÇ: Bu fotoğraflar FARKLI hayvanlara ait gibi görünüyor.")

if __name__ == "__main__":
    fotograflari_kiyasla(RESIM_1, RESIM_2)