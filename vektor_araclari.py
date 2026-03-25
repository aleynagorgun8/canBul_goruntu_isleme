import numpy as np
import cv2
from ultralytics import YOLO
from keras.applications.resnet50 import ResNet50, preprocess_input
from keras.utils import img_to_array

# Modelleri globalde tanımlıyoruz ki sunucu her istekte baştan yüklemesin (Singleton mantığı)
print("🧬 Yapay Zeka Modelleri Yükleniyor, Lütfen Bekle...")
yolo_model = YOLO('yolov8n.pt') 
resnet_model = ResNet50(weights='imagenet', include_top=False, pooling='avg')
print("✅ Modeller Hazır. HİBRİT (4096) Vektör Motoru Aktif.")

def resmi_vektore_cevir(img):
    """ResNet50 kullanarak resmin sayısal özetini çıkarır."""
    img_res = cv2.resize(img, (224, 224))
    x = img_to_array(img_res)
    x = np.expand_dims(x, axis=0)
    x = preprocess_input(x)
    # predict_on_batch kullanmak API'lerde daha hızlı ve güvenlidir
    return resnet_model.predict(x, verbose=0)[0]

def resimden_vektor_olustur(resim_yolu):
    """YOLO ve ResNet kullanarak hibrit biyometrik vektör oluşturur."""
    try:
        sonuclar = yolo_model(resim_yolu, verbose=False)
        ham_resim = cv2.imread(resim_yolu)
        if ham_resim is None: 
            return None
        
        # 1. Gövde Analizi (Resmin tamamı)
        img_rgb_govde = cv2.cvtColor(ham_resim, cv2.COLOR_BGR2RGB)
        v_govde = resmi_vektore_cevir(img_rgb_govde)
        
        # 2. Yüz/Kafa Analizi (YOLO ile tespit edilen bölge)
        v_yuz = v_govde  # Eğer yüz bulunamazsa gövde vektörüyle aynı olsun (boş kalmasın)
        
        for r in sonuclar:
            for box in r.boxes:
                # 15: Kedi, 16: Köpek (COCO dataset sınıfları)
                if int(box.cls[0]) in [15, 16]:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    # Kafa bölgesini odaklamak için üst %60'lık kısmı alıyoruz
                    kafa_h = int((y2 - y1) * 0.60)
                    kirpilmis_yuz = ham_resim[y1:y1 + kafa_h, x1:x2]
                    
                    if kirpilmis_yuz.size > 0:
                        v_yuz = resmi_vektore_cevir(cv2.cvtColor(kirpilmis_yuz, cv2.COLOR_BGR2RGB))
                    break # İlk bulunan hayvanın yüzünü al ve çık
        
        # 3. İki vektörü uç uca ekle (2048 + 2048 = 4096)
        v_final = np.concatenate([v_yuz, v_govde])
        
        # 4. Normalizasyon (Kosinüs benzerliği için şart)
        norm = np.linalg.norm(v_final)
        if norm > 0:
            return (v_final / norm).tolist()
        else:
            return [0.0] * 4096
            
    except Exception as e:
        print(f"❌ Vektör Hatası: {e}")
        return None