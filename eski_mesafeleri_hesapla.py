import veritabani_servisi
import math
import struct # Makine dilini (Hexadecimal EWKB) çözmek için gereken kütüphane

def mesafe_hesapla(lat1, lon1, lat2, lon2):
    """Haversine formülü ile iki koordinat arası mesafeyi hesaplar."""
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return None
    try:
        R = 6371.0
        dlat = math.radians(float(lat2) - float(lat1))
        dlon = math.radians(float(lon2) - float(lon1))
        a = math.sin(dlat/2)**2 + math.cos(math.radians(float(lat1))) * math.cos(math.radians(float(lat2))) * math.sin(dlon/2)**2
        return round(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a)), 1)
    except:
        return None

def konum_cozumle(konum_verisi):
    """Supabase'den gelen veriyi (Makine Dili, GeoJSON veya String) ayıklar."""
    if not konum_verisi:
        return None, None
    try:
        # 1. İHTİMAL: POSTGIS MAKİNE DİLİ (EWKB HEX) - Senin veritabanından gelen veri formatı!
        if isinstance(konum_verisi, str) and konum_verisi.startswith('0101000020'):
            # Hex kodunu baytlara (bytes) çeviriyoruz
            binary = bytes.fromhex(konum_verisi)
            # 9. byte'tan itibaren 16 bytelık alan (X ve Y koordinatları) saklıdır.
            # '<dd' -> Little-endian formatında 2 adet "double" (ondalıklı sayı) oku demektir.
            lon, lat = struct.unpack('<dd', binary[9:25])
            return lat, lon # Enlem ve Boylamı döndür
            
        # 2. İHTİMAL: Normal GeoJSON formatı
        if isinstance(konum_verisi, dict) and 'coordinates' in konum_verisi:
            return float(konum_verisi['coordinates'][1]), float(konum_verisi['coordinates'][0])
            
        # 3. İHTİMAL: Düz metin (String) formatı
        if isinstance(konum_verisi, str) and konum_verisi.startswith('POINT'):
            parcalar = konum_verisi.replace('POINT(', '').replace('POINT (', '').replace(')', '').split()
            return float(parcalar[1]), float(parcalar[0])
            
    except Exception as e:
        print(f"Konum ayrıştırma hatası: {e}")
    return None, None

def eski_eslesmeleri_kurtar():
    print("🔄 Veritabanındaki 'mesafesi hesaplanmamış' (NULL) eşleşmeler aranıyor...")
    
    sorgu = veritabani_servisi.supabase.table("eslesmeler").select("*").is_("mesafe_km", "null").execute()
    eslesmeler = sorgu.data
    
    if not eslesmeler:
        print("✅ Harika! Tüm eşleşmelerin mesafesi zaten hesaplanmış. Yapılacak bir şey yok.")
        return

    toplam = len(eslesmeler)
    print(f"📌 Toplam {toplam} adet eksik kayıt bulundu. Çeviri ve hesaplamalar başlıyor...\n")

    basarili = 0
    for index, eslesme in enumerate(eslesmeler, 1):
        eslesme_id = eslesme["id"]
        kayip_id = eslesme["kayip_ilan_id"]
        bulunan_id = eslesme["bulunan_ilan_id"]

        try:
            kayip_res = veritabani_servisi.supabase.table("kayip_ilanlar").select("konum").eq("id", kayip_id).maybe_single().execute()
            bulunan_res = veritabani_servisi.supabase.table("bulunan_ilanlar").select("konum").eq("id", bulunan_id).maybe_single().execute()

            k_lat, k_lng = konum_cozumle(kayip_res.data.get("konum")) if kayip_res and kayip_res.data else (None, None)
            b_lat, b_lng = konum_cozumle(bulunan_res.data.get("konum")) if bulunan_res and bulunan_res.data else (None, None)

            mesafe = mesafe_hesapla(k_lat, k_lng, b_lat, b_lng)

            if mesafe is not None:
                veritabani_servisi.supabase.table("eslesmeler").update({"mesafe_km": mesafe}).eq("id", eslesme_id).execute()
                print(f"[{index}/{toplam}] ID {eslesme_id} güncellendi: {mesafe} km")
                basarili += 1
            else:
                print(f"[{index}/{toplam}] ⚠️ ID {eslesme_id} atlandı: Çeviri başarısız veya konum yok.")
                
        except Exception as e:
            print(f"[{index}/{toplam}] ❌ Hata oluştu (ID {eslesme_id}): {e}")

    print("\n" + "="*40)
    print(f"🎉 KURTARMA İŞLEMİ TAMAMLANDI!")
    print(f"Başarıyla güncellenen kayıt sayısı: {basarili} / {toplam}")
    print("="*40)

if __name__ == "__main__":
    eski_eslesmeleri_kurtar()