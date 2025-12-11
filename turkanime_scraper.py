# turkanime_scraper.py
import requests
from bs4 import BeautifulSoup
import json
import re
from typing import List, Dict, Optional

class TurkAnimeScraper:
    """
    TürkAnime. co scraper
    """
    
    def __init__(self):
        self.base_url = "https://www.turkanime.co"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537. 36",
            "Accept": "application/json, text/plain, */*",
            "X-Requested-With": "XMLHttpRequest"
        })
        self.csrf_token = None
    
    def get_csrf_token(self) -> str:
        """Ana sayfadan CSRF token al"""
        try:
            response = self.session.get(self.base_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Meta tag'den token al
            token_meta = soup.find("meta", {"name": "csrf-token"})
            if token_meta:
                self.csrf_token = token_meta. get("content")
                print(f"✅ CSRF token alındı")
                return self.csrf_token
            
            # Input'tan token al (alternatif)
            token_input = soup.find("input", {"name": "_token"})
            if token_input:
                self.csrf_token = token_input.get("value")
                print(f"✅ CSRF token alındı (input)")
                return self.csrf_token
            
            print("⚠️ CSRF token bulunamadı")
            return None
            
        except Exception as e:
            print(f"❌ CSRF token hatası: {e}")
            return None
    
    def get_anime_id_from_url(self, anime_url: str) -> Optional[int]:
        """Anime sayfasından anime ID'sini çıkar"""
        try:
            response = self.session.get(anime_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Yöntem 1: data-id attribute
            anime_container = soup.find(attrs={"data-anime-id": True})
            if anime_container:
                return int(anime_container["data-anime-id"])
            
            # Yöntem 2: JavaScript değişkeninden
            scripts = soup.find_all("script")
            for script in scripts:
                if script.string and "animeId" in script.string:
                    match = re.search(r'animeId["\s:=]+(\d+)', script.string)
                    if match:
                        return int(match.group(1))
            
            # Yöntem 3: URL'den çıkar
            # https://www.turkanime.co/anime/solo-leveling
            slug = anime_url.rstrip('/').split('/')[-1]
            
            # API ile ID bul (eğer varsa)
            search_url = f"{self.base_url}/api/search"
            response = self.session.get(search_url, params={"q": slug})
            
            if response.status_code == 200:
                data = response.json()
                if data and len(data) > 0:
                    return data[0]. get("id")
            
            print("⚠️ Anime ID bulunamadı")
            return None
            
        except Exception as e:
            print(f"❌ Anime ID çekme hatası: {e}")
            return None
    
    def get_episodes(self, anime_id: int) -> List[Dict]:
        """Anime'nin bölümlerini çek"""
        try:
            print(f"📡 Bölümler çekiliyor (Anime ID: {anime_id})")
            
            # CSRF token gerekiyorsa al
            if not self.csrf_token:
                self.get_csrf_token()
            
            # API isteği
            url = f"{self.base_url}/ajax/bolumler"
            
            # GET veya POST dene
            response = self.session.get(url, params={"anime_id": anime_id})
            
            if response.status_code != 200:
                # POST dene
                response = self.session.post(
                    url, 
                    data={"anime_id": anime_id, "_token": self.csrf_token}
                )
            
            if response.status_code == 200:
                data = response. json()
                episodes = data.get("episodes", [])
                print(f"✅ {len(episodes)} bölüm bulundu")
                return episodes
            else:
                print(f"❌ Bölüm listesi alınamadı: HTTP {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Bölüm çekme hatası: {e}")
            return []
    
    def get_episode_sources(self, episode_id: int) -> List[Dict]:
        """Bölümün video kaynaklarını çek"""
        try:
            print(f"🎥 Video kaynakları çekiliyor (Episode ID: {episode_id})")
            
            if not self.csrf_token:
                self.get_csrf_token()
            
            url = f"{self.base_url}/ajax/episode/sources/{episode_id}"
            
            data = {"_token": self.csrf_token}
            
            response = self.session.post(url, data=data)
            
            if response.status_code == 200:
                result = response.json()
                sources = result.get("sources", [])
                print(f"✅ {len(sources)} video kaynağı bulundu")
                return sources
            else:
                print(f"❌ Video kaynakları alınamadı: HTTP {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Video kaynakları hatası: {e}")
            return []
    
    def scrape_anime(self, anime_url: str) -> Dict:
        """Tam anime scraping (metadata + bölümler + videolar)"""
        try:
            print(f"\n🎬 Anime scraping başlıyor: {anime_url}\n")
            
            # 1. Anime ID'sini al
            anime_id = self. get_anime_id_from_url(anime_url)
            
            if not anime_id:
                print("❌ Anime ID alınamadı, HTML scraping deneniyor...")
                return self.scrape_anime_html(anime_url)
            
            # 2. Anime metadata
            response = self.session.get(anime_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            title_elem = soup.find("h1")
            title = title_elem. get_text(strip=True) if title_elem else "Bilinmeyen"
            
            # 3. Bölümleri çek
            episodes = self.get_episodes(anime_id)
            
            # 4. Her bölüm için video kaynaklarını çek
            episodes_with_videos = []
            
            for i, episode in enumerate(episodes, 1):
                ep_id = episode.get("id")
                ep_num = episode.get("number", i)
                
                print(f"\n📺 Bölüm {ep_num} işleniyor...")
                
                sources = self.get_episode_sources(ep_id)
                
                episodes_with_videos.append({
                    "episode_number": ep_num,
                    "title": episode.get("title", f"Bölüm {ep_num}"),
                    "slug": episode.get("slug"),
                    "video_sources": [
                        {
                            "source_name": src.get("name", "other"). lower(),
                            "video_url": src.get("url"),
                            "quality": "1080p",
                            "fansub_id": 1
                        }
                        for src in sources
                    ]
                })
            
            result = {
                "anime": {
                    "title": title,
                    "anime_id": anime_id,
                    "url": anime_url
                },
                "episodes": episodes_with_videos
            }
            
            print(f"\n✅ Scraping tamamlandı!")
            print(f"📺 {len(episodes_with_videos)} bölüm")
            print(f"🎥 {sum(len(ep['video_sources']) for ep in episodes_with_videos)} video kaynağı")
            
            return result
            
        except Exception as e:
            print(f"❌ Scraping hatası: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def scrape_anime_html(self, anime_url: str) -> Dict:
        """HTML'den bölüm listesi çıkar (fallback)"""
        try:
            print("🔧 HTML scraping modu...")
            
            response = self.session.get(anime_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Bölüm linklerini bul
            episode_links = soup.select('a[href*="bolum"]')
            
            episodes = []
            
            for link in episode_links:
                href = link.get("href")
                text = link.get_text(strip=True)
                
                # Bölüm numarasını çıkar
                match = re.search(r'(\d+)', text)
                ep_num = int(match.group(1)) if match else len(episodes) + 1
                
                episodes.append({
                    "episode_number": ep_num,
                    "title": text,
                    "url": href if href. startswith("http") else f"{self.base_url}{href}",
                    "video_sources": []
                })
            
            # Title
            title_elem = soup.find("h1")
            title = title_elem.get_text(strip=True) if title_elem else "Bilinmeyen"
            
            result = {
                "anime": {
                    "title": title,
                    "url": anime_url
                },
                "episodes": episodes
            }
            
            print(f"✅ HTML scraping: {len(episodes)} bölüm bulundu")
            
            return result
            
        except Exception as e:
            print(f"❌ HTML scraping hatası: {e}")
            return None
    
    def save_to_json(self, data: Dict, filename: str):
        """Veriyi JSON dosyasına kaydet"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Kaydedildi: {filename}")


# ===== KULLANIM =====
if __name__ == "__main__":
    scraper = TurkAnimeScraper()
    
    print("""
╔═══════════════════════════════════════╗
║   🎬 TÜRKANIME SCRAPER                ║
╚═══════════════════════════════════════╝
    """)
    
    anime_url = input("\n📝 Anime URL'ini girin: ").strip()
    
    if not anime_url:
        anime_url = "https://www. turkanime.co/anime/solo-leveling"
        print(f"Varsayılan: {anime_url}")
    
    # Scrape
    data = scraper.scrape_anime(anime_url)
    
    if data:
        # Kaydet
        slug = anime_url.rstrip('/').split('/')[-1]
        filename = f"turkanime_{slug}_data.json"
        scraper. save_to_json(data, filename)
        
        print(f"\n🎉 İşlem tamamlandı!")
        print(f"📁 Dosya: {filename}")
    else:
        print("\n❌ Scraping başarısız!")