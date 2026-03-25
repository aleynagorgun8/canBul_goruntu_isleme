import os
import requests
import vektor_araclari
import veritabani_servisi

# --- AYARLAR ---
TEST_RESIM_YOLU = r"C:\Users\gorgu\OneDrive\Masaüstü\test3.jpg"

def lokum_test_et():
    try:
        print(f"📸 Test resmi okunuyor: {TEST_RESIM_YOLU}")
        
        # 1. Biyometrik Vektör Oluştur
        vektor = vektor_araclari.resimden_vektor_olustur(TEST_RESIM_YOLU)
        
        if vektor is None:
            print("❌ HATA: Vektör oluşturulamadı!")
            return

        # 2. Supabase Sorgusu 
        payload = {
            "query_embedding": vektor,
            "match_threshold": 0.1, 
            "match_count": 5
        }

        response = requests.post(
            f"{veritabani_servisi.SUPABASE_URL}/rest/v1/rpc/match_pet_photos",
            json=payload,
            headers={
                "apikey": veritabani_servisi.SUPABASE_ANAHTAR,
                "Authorization": f"Bearer {veritabani_servisi.SUPABASE_ANAHTAR}"
            }
        )

        if response.status_code == 200:
            sonuclar = response.json()
            print(f"\n✨ Eşleşme Sayısı: {len(sonuclar)}")
            print("-" * 50)
            
            for i, sonuc in enumerate(sonuclar, 1):
                benzerlik = round(float(sonuc.get('similarity', 0)) * 100, 2)
                #Veritabanından gelen foto_url bilgisini buradan alıyoruz
                foto_url = sonuc.get('foto_url', 'Link bulunamadı') 
                ilan_id = sonuc.get('ilan_id', 'ID yok')
                
                print(f"{i}. Hayvan (İlan ID: {ilan_id})")
                print(f"  Benzerlik: %{benzerlik}")
                print(f"  🔗 Foto Linki: {foto_url}")
                print("-" * 50)
        else:
            print(f"❌ Supabase Hatası: {response.status_code} - {response.text}")

    except Exception as e:
        print(f"Beklenmeyen Hata: {str(e)}")

if __name__ == "__main__":
    lokum_test_et()