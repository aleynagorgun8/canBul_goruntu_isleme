import os, shutil, uuid, math, struct
from fastapi import FastAPI, File, UploadFile, Form
import vektor_araclari, veritabani_servisi

app = FastAPI()

def mesafe_hesapla(lat1, lon1, lat2, lon2):
    """Haversine formülü ile iki koordinat arası mesafeyi KM cinsinden hesaplar."""
    if lat1 is None or lon1 is None or lat2 is None or lon2 is None:
        return None
    try:
        R = 6371.0 # Dünya yarıçapı
        dlat = math.radians(float(lat2) - float(lat1))
        dlon = math.radians(float(lon2) - float(lon1))
        a = math.sin(dlat/2)**2 + math.cos(math.radians(float(lat1))) * math.cos(math.radians(float(lat2))) * math.sin(dlon/2)**2
        mesafe = R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return round(mesafe, 1) # Virgülden sonra 1 basamak (Örn: 12.5)
    except:
        return None

def konum_cozumle(konum_verisi):
    """Supabase'den gelen veriyi (Makine Dili, GeoJSON veya String) ayıklar."""
    if not konum_verisi:
        return None, None
    try:
        # 1. İHTİMAL: POSTGIS MAKİNE DİLİ (EWKB HEX)
        if isinstance(konum_verisi, str) and konum_verisi.startswith('0101000020'):
            binary = bytes.fromhex(konum_verisi)
            lon, lat = struct.unpack('<dd', binary[9:25])
            return lat, lon
            
        # 2. İHTİMAL: GeoJSON formatı
        if isinstance(konum_verisi, dict) and 'coordinates' in konum_verisi:
            return float(konum_verisi['coordinates'][1]), float(konum_verisi['coordinates'][0])
            
        # 3. İHTİMAL: Düz metin (String) formatı
        if isinstance(konum_verisi, str) and konum_verisi.startswith('POINT'):
            parcalar = konum_verisi.replace('POINT(', '').replace('POINT (', '').replace(')', '').split()
            return float(parcalar[1]), float(parcalar[0]) # lat, lng
            
    except Exception as e:
        print(f"Konum ayrıştırma hatası: {e}")
    return None, None

@app.post("/ilan-ver-ve-tara")
async def ilan_ver_ve_tara(
    kullanici_id: str = Form(...), ilan_id: str = Form(...),
    ilan_tipi: str = Form(...), lat: str = Form(...),
    lng: str = Form(...), dosya: UploadFile = File(...)
):
    try:
        # 1. Fotoğrafı diske al
        yol = f"gecici_{uuid.uuid4()}.jpg"
        with open(yol, "wb") as b: shutil.copyfileobj(dosya.file, b)

        # 2. Vektör Oluştur ve DB'ye yaz
        v = vektor_araclari.resimden_vektor_olustur(yol)
        if v is None: return {"hata": "Vektör hatası"}
        v_list = v.tolist() if hasattr(v, "tolist") else v
        
        veritabani_servisi.supabase.table("ilan_fotograflari").update({"yuz_vektoru": v_list}).eq("ilan_id", ilan_id).execute()

        # 3. ZIT ARAMA (Kayıp -> Bulunan | Bulunan -> Kayıp)
        zıt_tip = "bulunan" if ilan_tipi == "kayip" else "kayip"
        hedef_tablo = "bulunan_ilanlar" if ilan_tipi == "kayip" else "kayip_ilanlar"

        res = veritabani_servisi.supabase.rpc("match_pet_photos", {
            "query_embedding": v_list, "match_threshold": 0.45, "match_count": 10, "hedef_tip": zıt_tip
        }).execute()

        if res.data:
            gruplar = {}
            for r in res.data:
                hid = r['ilan_id']
                
                # Hedef ilanın konumunu veritabanından çekiyoruz
                detay_res = veritabani_servisi.supabase.table(hedef_tablo).select("konum").eq("id", hid).single().execute()
                
                hedef_lat, hedef_lng = None, None
                if detay_res.data and "konum" in detay_res.data:
                    hedef_lat, hedef_lng = konum_cozumle(detay_res.data["konum"])
                
                # İki ilan arasındaki mesafeyi hesapla
                hesaplanan_mesafe = mesafe_hesapla(lat, lng, hedef_lat, hedef_lng)
                
                # --- MESAFE FİLTRESİ ---
                MAX_KILOMETRE = 100.0 
                if hesaplanan_mesafe is not None and hesaplanan_mesafe > MAX_KILOMETRE:
                    print(f"🚫 Eşleşme reddedildi: Çok uzak ({hesaplanan_mesafe} km)")
                    continue 

                if hid not in gruplar:
                    gruplar[hid] = {
                        "skor": r['similarity'], 
                        "adet": 1, 
                        "url": r['foto_url'],
                        "mesafe": hesaplanan_mesafe
                    }
                else:
                    gruplar[hid]["adet"] += 1
                    gruplar[hid]["skor"] = max(gruplar[hid]["skor"], r['similarity'])

            # 4. En iyi 5'i DB'ye kaydet
            for hid, d in list(gruplar.items())[:5]:
                kayit_verisi = {
                    "kayip_ilan_id": ilan_id if ilan_tipi == "kayip" else hid,
                    "bulunan_ilan_id": hid if ilan_tipi == "kayip" else ilan_id,
                    "eslesme_skoru": d['skor'],
                    "mesafe_km": d['mesafe'], 
                    "foto_sayisi": d['adet']
                }
                veritabani_servisi.supabase.table("eslesmeler").insert(kayit_verisi).execute()
                mesafe_yazisi = f"{d['mesafe']} km" if d['mesafe'] is not None else "Bilinmiyor"
                print(f"✅ Eşleşme Kaydedildi: %{round(d['skor']*100, 2)} | Mesafe: {mesafe_yazisi}")

        # Geçici resmi sil
        if os.path.exists(yol):
            os.remove(yol)
            
        return {"durum": "tamam"}
    except Exception as e:
        print(f"Hata: {e}")
        # Hata durumunda da çöp kalmasın
        if 'yol' in locals() and os.path.exists(yol):
            os.remove(yol)
        return {"durum": "hata"}