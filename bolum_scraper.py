import requests
import json
import re
import time

class SibnetScraper:
    def __init__(self):
        # 1. Tarayıcı gibi görünmek için Header ayarları
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://video.sibnet.ru/',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'X-Requested-With': 'XMLHttpRequest'
        }
        # Sibnet Playlist API URL yapısı
        self.base_api_url = "https://video.sibnet.ru/export/playlist_xml.php?videoid={}&format=json"

    def get_playlist(self, video_id):
        """
        Verilen Video ID için API'den playlist verisini çeker.
        """
        target_url = self.base_api_url.format(video_id)
        print(f"📡 API'ye bağlanılıyor: {target_url}")
        
        try:
            response = requests.get(target_url, headers=self.headers, timeout=10)
            if response.status_code == 200:
                try:
                    # Bazen sunucu XML header ile JSON döndürür, onu parse ediyoruz
                    return response.json()
                except json.JSONDecodeError:
                    print("❌ Hata: Gelen veri JSON formatında değil.")
                    return None
            else:
                print(f"❌ İstek başarısız oldu. Kod: {response.status_code}")
                return None
        except Exception as e:
            print(f"❌ Bağlantı hatası: {e}")
            return None

    def clean_data(self, raw_data):
        """
        Ham JSON verisini işler, temizler ve kalıcı linkleri oluşturur.
        """
        if not raw_data:
            return []

        cleaned_episodes = []
        
        print(f"⚙️ {len(raw_data)} adet video işleniyor...")

        for item in raw_data:
            raw_title = item.get('title', 'Bilinmeyen Bölüm')
            raw_file_url = item.get('file', '')

            # --- 1. KALICI LINK OLUŞTURMA (En Önemli Kısım) ---
            # Geçici link: //video.sibnet.ru/v/HASH/ID.mp4
            # Bizim ihtiyacımız olan ID: ID
            try:
                # Dosya yolunu parçala ve sadece son kısımdaki sayıyı al
                filename = raw_file_url.split('/')[-1] # "5932105.mp4"
                video_id = filename.replace('.mp4', '') # "5932105"
                
                # Kalıcı Embed Linki (Yıllarca çalışır)
                permanent_link = f"https://video.sibnet.ru/shell.php?videoid={video_id}"
            except Exception as e:
                print(f"⚠️ Link oluşturulurken hata: {e}")
                continue

            # --- 2. BAŞLIK VE BÖLÜM NO AYIKLAMA ---
            # Örnek başlıklar: "1350_1x15", "Naruto S1E5", "One Piece 1050"
            episode_info = self.extract_episode_info(raw_title)

            # Temizlenmiş objeyi oluştur
            episode_data = {
                "original_title": raw_title,
                "season": episode_info['season'],
                "episode": episode_info['episode'],
                "embed_url": permanent_link, # Veritabanına bu gidecek
                "video_id": video_id,
                "thumbnail": item.get('image', '')
            }
            
            cleaned_episodes.append(episode_data)
            
        return cleaned_episodes

    def extract_episode_info(self, title_str):
        """
        Regex kullanarak başlık içinden Sezon ve Bölüm numarasını bulur.
        Örn: "1350_1x15" -> Sezon 1, Bölüm 15
        """
        # Desen 1: 1x15 formatı
        match_x = re.search(r'(\d+)x(\d+)', title_str)
        if match_x:
            return {"season": int(match_x.group(1)), "episode": int(match_x.group(2))}
        
        # Desen 2: S01E15 formatı
        match_s = re.search(r'[Ss](\d+)[Ee](\d+)', title_str)
        if match_s:
            return {"season": int(match_s.group(1)), "episode": int(match_s.group(2))}

        # Desen 3: Sadece sayı varsa (Bölüm numarası varsayılır)
        # Genellikle başlığın sonundaki sayılar bölüm numarasıdır
        numbers = re.findall(r'\d+', title_str)
        if numbers:
            return {"season": 1, "episode": int(numbers[-1])} # Son bulunan sayı
            
        return {"season": 1, "episode": 1} # Hiçbir şey bulunamazsa varsayılan

    def export_to_json(self, data, filename="output.json"):
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"✅ Veriler '{filename}' dosyasına kaydedildi.")

# --- KULLANIM ---
if __name__ == "__main__":
    scraper = SibnetScraper()
    
    # SENİN GÖRSELDEKİ ÖRNEK ID (Bu ana bir video ID'si olmalı)
    # Network sekmesinde gördüğün playlist_xml.php?videoid=5572574 kısmındaki ID
    MAIN_VIDEO_ID = "5572574" 

    # 1. Veriyi Çek
    raw_data = scraper.get_playlist(MAIN_VIDEO_ID)
    
    # 2. Veriyi İşle
    if raw_data:
        clean_list = scraper.clean_data(raw_data)
        
        # 3. Sonucu Göster (Test Amaçlı)
        print("-" * 50)
        print(f"Toplam {len(clean_list)} bölüm bulundu.")
        for ep in clean_list[:3]: # Sadece ilk 3 tanesini ekrana yaz
            print(f"Bölüm: {ep['episode']} | Link: {ep['embed_url']}")
        print("...")
        print("-" * 50)

        # 4. JSON Olarak Kaydet (Supabase'e atmadan önce kontrol için)
        scraper.export_to_json(clean_list)
        
        # --- SUPABASE'E YÜKLEME KISMI (İsteğe Bağlı) ---
        # Eğer supabase-py kütüphanesini kurduysan (pip install supabase)
        # aşağıdaki yorum satırlarını açarak veriyi direkt veritabanına basabilirsin.
        
        """
        from supabase import create_client, Client
        
        url: str = "SENIN_SUPABASE_URL"
        key: str = "SENIN_SUPABASE_SERVICE_ROLE_KEY" # Yazma yetkisi olan key
        supabase: Client = create_client(url, key)
        
        for episode in clean_list:
            data_to_insert = {
                "anime_id": 123, # Bu anime veritabanında hangi ID'deyse
                "episode_number": episode['episode'],
                "video_url": episode['embed_url'], # Temiz link
                "title": episode['original_title']
            }
            
            # Veritabanına ekle (Upsert mantığı: varsa güncelle, yoksa ekle)
            try:
                supabase.table("episodes").upsert(data_to_insert).execute()
                print(f"Bölüm {episode['episode']} yüklendi.")
            except Exception as e:
                print(f"Hata: {e}")
        """