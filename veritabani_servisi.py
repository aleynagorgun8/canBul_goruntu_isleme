from supabase import create_client, Client
import numpy as np

# 1. Supabase Bağlantı Bilgileri
SUPABASE_URL = "https://rhlsacfixmnsdcfnchul.supabase.co"
SUPABASE_ANAHTAR = "sb_secret_5vXk3_BtibdpRAdykLqJ5w_4JjYcvHd"

# 2. İstemciyi Başlat
supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANAHTAR)

def yeni_ilan_kaydet(ilan_id, ilan_tipi, resim_linki, vektor):
    """Hibrit vektörü (4096) ve ilan detaylarını kaydeder."""
    try:
        # Not: Veritabanındaki sütun adının 'yuz_vektoru' yerine 
        # genel bir isim olması daha iyi olurdu ama mevcut yapını bozmuyorum.
        yeni_veri = {
            "ilan_id": ilan_id,
            "ilan_tipi": ilan_tipi,
            "foto_url": resim_linki,
            "yuz_vektoru": vektor # 4096'lık liste
        }
        
        islem = supabase.table("ilan_fotograflari").insert(yeni_veri).execute()
        return islem.data
    
    except Exception as hata:
        print(f"❌ Kayıt hatası: {str(hata)}")
        return None

def benzer_hayvanlari_ara(sorgu_vektoru, benzerlik_siniri=0.0, adet=5):
    """Vektör benzerliğine göre en yakın 5 fotoğrafı getirir."""
    try:
        parametreler = {
            "query_embedding": sorgu_vektoru,
            "match_threshold": benzerlik_siniri,
            "match_count": adet
        }
        
        # Supabase RPC (PostgreSQL fonksiyonu) çağrısı
        arama_sonucu = supabase.rpc("match_pet_photos", parametreler).execute()
        return arama_sonucu.data # [{'ilan_id': 1, 'similarity': 0.85}, ...]
    
    except Exception as hata:
        print(f"❌ RPC Arama hatası: {str(hata)}")
        return []

def bildirim_gonder(kullanici_id, mesaj, ilan_id):
    """Eşleşme bulunduğunda DB'ye bildirim satırı ekler."""
    try:
        veri = {
            "user_id": kullanici_id,
            "mesaj": mesaj,
            "ilan_id": ilan_id,
            "okundu": False
        }
        supabase.table("notifications").insert(veri).execute()
        print(f"🔔 Bildirim gönderildi: {kullanici_id}")
    except Exception as e:
        print(f"❌ Bildirim hatası: {e}")