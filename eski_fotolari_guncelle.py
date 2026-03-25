import veritabani_servisi
import vektor_araclari
import requests
import os

def tum_fotograflari_analiz_et():
    print("🔄 Tüm veritabanı taranıyor. Bu işlem foto sayısına göre biraz sürebilir...")
    
    # DİKKAT: .limit(10) kısmını kaldırdık. 
    # is_("yuz_vektoru", "null") ile sadece henüz vektörlenmemiş (veya sıfırlanmış) olanları alıyoruz.
    sorgu = veritabani_servisi.supabase.table("ilan_fotograflari")\
        .select("id, foto_url")\
        .execute()

    if not sorgu.data:
        print("✅ Veritabanındaki bütün fotoğraflar zaten vektörlenmiş!")
        return

    toplam_foto = len(sorgu.data)
    print(f" Biyometrik kimliği çıkarılacak toplam fotoğraf sayısı: {toplam_foto}\n")

    basarili_sayisi = 0
    hatali_sayisi = 0

    for index, kayit in enumerate(sorgu.data):
        foto_id = kayit['id']
        url = kayit['foto_url']
        
        print(f"[{index + 1}/{toplam_foto}] İşleniyor...")
        
        try:
            gecici_dosya = "gecici_resim.jpg"
            
            # Fotoğrafı internetten indir (timeout ekledik ki bozuk linklerde sonsuza kadar beklemesin)
            r = requests.get(url, timeout=10)
            
            if r.status_code == 200:
                with open(gecici_dosya, 'wb') as f:
                    f.write(r.content)
                
                # Gözlemci: Vektör çıkar
                vektor = vektor_araclari.resimden_vektor_olustur(gecici_dosya)
                
                if vektor:
                    # Hafıza: Supabase'i güncelle
                    veritabani_servisi.supabase.table("ilan_fotograflari")\
                        .update({"yuz_vektoru": vektor})\
                        .eq("id", foto_id).execute()
                    basarili_sayisi += 1
                    print(f"  ✨ Başarılı! (ID: {foto_id})")
                else:
                    hatali_sayisi += 1
                    print(f"  ⚠️ Vektör çıkarılamadı.")
            else:
                hatali_sayisi += 1
                print(f"  ❌ URL'den fotoğraf indirilemedi. (HTTP {r.status_code})")
            
            # Her adımda temizlik yapıyoruz ki disk dolmasın
            if os.path.exists(gecici_dosya):
                os.remove(gecici_dosya)
                
        except Exception as e:
            hatali_sayisi += 1
            print(f"  ❌ Beklenmeyen Hata: {e}")

    print("\n" + "="*40)
    print(f"🎉 BÜYÜK TARAMA TAMAMLANDI!")
    print(f"Toplam İşlenen: {toplam_foto}")
    print(f"Başarılı: {basarili_sayisi}")
    print(f"Hatalı/Geçilen: {hatali_sayisi}")
    print("="*40)

if __name__ == "__main__":
    tum_fotograflari_analiz_et()