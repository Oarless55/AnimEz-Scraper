# video_source_scraper.py
import requests
from bs4 import BeautifulSoup
import json
import time
import os
from typing import List, Dict, Optional
from supabase import create_client, Client

class VideoSourceScraper:
    """Sadece video kaynaklarını çeken scraper"""
    
    def __init__(self, supabase_url: str = None, supabase_key: str = None):
        # Supabase bağlantısı (opsiyonel)
        self.supabase = None
        if supabase_url and supabase_key:
            self.supabase = create_client(supabase_url, supabase_key)
        
        # HTTP session
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5. 0 (Windows NT 10. 0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7"
        })
        
        # Cache
        self.cache = {}
        
        # Çıktı klasörü
        self.output_dir = "video_sources"
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"📁 Klasör oluşturuldu: {self.output_dir}")
    
    def sanitize_filename(self, filename: str) -> str:
        """Dosya adı için güvenli string"""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '')
        filename = filename.replace(' ', '_'). lower()
        return filename[:200] if len(filename) > 200 else filename
    
    def extract_video_links(self, episode_url: str) -> List[Dict]:
        """
        Bölüm sayfasından video linklerini çıkarır
        
        ÖRNEK KULLANIM:
        - TürkAnime: iframe src'lerini yakalar
        - Dizipal: player linklerini yakalar
        - AnimeciX: video tag'lerini yakalar
        """
        try:
            print(f"📡 Video linkleri çekiliyor: {episode_url}")
            
            response = self.session.get(episode_url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            video_sources = []
            
            # ===== YÖNTEM 1: IFRAME TAGLERİ =====
            iframes = soup.find_all('iframe')
            for iframe in iframes:
                src = iframe. get('src') or iframe.get('data-src')
                if src:
                    # Kaynak belirleme
                    source_name = self.identify_source(src)
                    
                    video_sources.append({
                        'source_name': source_name,
                        'video_url': src,
                        'quality': self.extract_quality(iframe),
                        'type': 'iframe'
                    })
            
            # ===== YÖNTEM 2: VIDEO TAGLERİ =====
            videos = soup.find_all('video')
            for video in videos:
                # Source tag'leri
                sources = video.find_all('source')
                for source in sources:
                    src = source.get('src')
                    if src:
                        video_sources.append({
                            'source_name': 'direct',
                            'video_url': src,
                            'quality': source.get('label', '1080p'),
                            'type': 'video'
                        })
                
                # Video src (eğer direkt varsa)
                direct_src = video.get('src')
                if direct_src:
                    video_sources.append({
                        'source_name': 'direct',
                        'video_url': direct_src,
                        'quality': '1080p',
                        'type': 'video'
                    })
            
            # ===== YÖNTEM 3: PLAYER DIV'LERİ =====
            # TürkAnime tarzı siteler için
            player_divs = soup.select('. player, .video-player, [id*="player"], [class*="player"]')
            for div in player_divs:
                data_src = div.get('data-src') or div.get('data-url') or div.get('data-video')
                if data_src:
                    source_name = self. identify_source(data_src)
                    video_sources.append({
                        'source_name': source_name,
                        'video_url': data_src,
                        'quality': '1080p',
                        'type': 'player'
                    })
            
            # ===== YÖNTEM 4: JAVASCRIPT İÇİNDEKİ LINKLER =====
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string:
                    # TAU video pattern
                    if 'tau-video' in script.string or 'tau. xyz' in script.string:
                        import re
                        tau_matches = re.findall(r'https? ://[^\s"\'<>]+tau[^\s"\'<>]+', script.string)
                        for match in tau_matches:
                            video_sources.append({
                                'source_name': 'tau',
                                'video_url': match,
                                'quality': '1080p',
                                'type': 'embedded'
                            })
                    
                    # OK. RU pattern
                    if 'ok.ru' in script.string:
                        import re
                        okru_matches = re.findall(r'https?://ok\.ru/[^\s"\'<>]+', script.string)
                        for match in okru_matches:
                            video_sources.append({
                                'source_name': 'okru',
                                'video_url': match,
                                'quality': '720p',
                                'type': 'embedded'
                            })
                    
                    # Sibnet pattern
                    if 'sibnet' in script.string:
                        import re
                        sibnet_matches = re.findall(r'https?://[^\s"\'<>]*sibnet[^\s"\'<>]*', script.string)
                        for match in sibnet_matches:
                            video_sources.append({
                                'source_name': 'sibnet',
                                'video_url': match,
                                'quality': '720p',
                                'type': 'embedded'
                            })
            
            # ===== YÖNTEM 5: LINK TAGLERİ (ALTERNATIF PLAYER) =====
            links = soup.select('a[href*="player"], a[href*="watch"], a[data-video]')
            for link in links:
                href = link.get('href') or link.get('data-video')
                if href and ('player' in href or 'embed' in href or 'watch' in href):
                    source_name = self.identify_source(href)
                    video_sources.append({
                        'source_name': source_name,
                        'video_url': href,
                        'quality': '1080p',
                        'type': 'link'
                    })
            
            # Duplicate temizleme
            unique_sources = []
            seen_urls = set()
            for source in video_sources:
                url = source['video_url']
                if url not in seen_urls:
                    seen_urls. add(url)
                    unique_sources.append(source)
            
            print(f"✅ {len(unique_sources)} video linki bulundu")
            
            return unique_sources
            
        except Exception as e:
            print(f"❌ Video çekme hatası: {e}")
            return []
    
    def identify_source(self, url: str) -> str:
        """URL'den video kaynağını belirler"""
        url_lower = url.lower()
        
        if 'tau' in url_lower or 'tau-video' in url_lower:
            return 'tau'
        elif 'ok.ru' in url_lower or 'odnoklassniki' in url_lower:
            return 'okru'
        elif 'mail.ru' in url_lower:
            return 'mailru'
        elif 'drive.google' in url_lower or 'docs.google' in url_lower:
            return 'gdrive'
        elif 'sibnet' in url_lower:
            return 'sibnet'
        elif 'youtube' in url_lower or 'youtu.be' in url_lower:
            return 'youtube'
        elif 'dailymotion' in url_lower:
            return 'dailymotion'
        elif 'vimeo' in url_lower:
            return 'vimeo'
        elif 'fembed' in url_lower:
            return 'fembed'
        elif 'streamtape' in url_lower:
            return 'streamtape'
        else:
            return 'other'
    
    def extract_quality(self, element) -> str:
        """HTML elementinden kalite bilgisi çıkarır"""
        # data-quality attribute
        quality = element.get('data-quality')
        if quality:
            return quality
        
        # label attribute
        label = element.get('label')
        if label and ('p' in label.lower() or 'hd' in label.lower()):
            return label
        
        # class içinde kalite bilgisi
        classes = element.get('class', [])
        for cls in classes:
            if 'hd' in cls.lower():
                return '1080p'
            elif '720' in cls:
                return '720p'
            elif '480' in cls:
                return '480p'
        
        # Varsayılan
        return '1080p'
    
    def scrape_anime_videos(self, base_url: str, episode_pattern: str, 
                           start_ep: int = 1, end_ep: int = 12) -> Dict:
        """
        Bir anime'nin tüm bölümlerinin video kaynaklarını çeker
        
        Args:
            base_url: Sitenin ana URL'i (örn: https://turkanime.co)
            episode_pattern: Bölüm URL pattern'i (örn: /anime/spy-family/bolum-{ep})
            start_ep: Başlangıç bölümü
            end_ep: Bitiş bölümü
        
        Returns:
            Dict: Bölüm numarası -> video kaynakları
        """
        results = {}
        
        for ep_num in range(start_ep, end_ep + 1):
            # URL oluştur
            ep_url = base_url + episode_pattern.format(ep=ep_num)
            
            print(f"\n📺 Bölüm {ep_num} çekiliyor...")
            
            # Video kaynaklarını çek
            sources = self.extract_video_links(ep_url)
            
            results[ep_num] = {
                'episode_number': ep_num,
                'url': ep_url,
                'video_sources': sources
            }
            
            # Rate limiting
            time.sleep(1)
        
        return results
    
    def save_to_json(self, data: Dict, anime_slug: str) -> str:
        """Video verilerini JSON'a kaydet"""
        filename = f"{self.sanitize_filename(anime_slug)}_videos.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Kaydedildi: {filepath}")
        return filepath
    
    def save_to_supabase(self, episode_id: int, video_sources: List[Dict], fansub_id: int = 1):
        """Video kaynaklarını Supabase'e kaydet"""
        if not self.supabase:
            print("⚠️ Supabase bağlantısı yok")
            return
        
        try:
            for source in video_sources:
                self.supabase.table('video_sources').insert({
                    'episode_id': episode_id,
                    'source_name': source['source_name'],
                    'video_url': source['video_url'],
                    'quality': source. get('quality', '1080p'),
                    'fansub_id': fansub_id
                }).execute()
            
            print(f"✅ {len(video_sources)} video kaynağı Supabase'e eklendi")
            
        except Exception as e:
            print(f"❌ Supabase kayıt hatası: {e}")


# ===== KULLANIM ÖRNEĞİ =====
if __name__ == "__main__":
    # Supabase bilgileriniz (opsiyonel)
    SUPABASE_URL = "https://your-project.supabase.co"
    SUPABASE_KEY = "your-anon-key"
    
    scraper = VideoSourceScraper(SUPABASE_URL, SUPABASE_KEY)
    
    print("""
╔═══════════════════════════════════════╗
║   🎥 VIDEO SOURCE SCRAPER            ║
╚═══════════════════════════════════════╝
    """)
    
    print("\n📋 Kullanım Modu:\n")
    print("1. 🔗 Tek bölüm URL'den video çek")
    print("2. 📺 Tüm sezon video kaynaklarını çek")
    print("0. ❌ Çıkış\n")
    
    choice = input("Seçiminiz (0-2): ").strip()
    
    if choice == "1":
        episode_url = input("\n🔗 Bölüm URL'ini girin: ").strip()
        
        if not episode_url:
            print("❌ URL boş olamaz!")
            exit(1)
        
        sources = scraper.extract_video_links(episode_url)
        
        if sources:
            print(f"\n✅ {len(sources)} video kaynağı bulundu:\n")
            for i, source in enumerate(sources, 1):
                print(f"{i}. {source['source_name']. upper()}")
                print(f"   URL: {source['video_url'][:80]}...")
                print(f"   Kalite: {source['quality']}\n")
            
            # JSON'a kaydet
            save = input("JSON'a kaydetmek ister misiniz? (e/h): ").strip().lower()
            if save == 'e':
                slug = input("Anime slug girin (örn: spy-family): ").strip()
                data = {'1': {'episode_number': 1, 'video_sources': sources}}
                scraper.save_to_json(data, slug)
        else:
            print("❌ Video kaynağı bulunamadı!")
    
    elif choice == "2":
        base_url = input("\n🌐 Site URL'i (örn: https://turkanime.co): ").strip()
        pattern = input("📝 Bölüm pattern'i (örn: /anime/spy-family/bolum-{ep}): ").strip()
        start = int(input("🔢 Başlangıç bölümü: "). strip() or "1")
        end = int(input("🔢 Bitiş bölümü: ").strip() or "12")
        slug = input("📌 Anime slug (örn: spy-family): ").strip()
        
        results = scraper.scrape_anime_videos(base_url, pattern, start, end)
        
        # Kaydet
        filepath = scraper.save_to_json(results, slug)
        
        # İstatistikler
        total_sources = sum(len(ep['video_sources']) for ep in results.values())
        print(f"\n📊 Özet:")
        print(f"  📺 Bölüm: {len(results)}")
        print(f"  🎥 Toplam video: {total_sources}")
        print(f"  📁 Dosya: {filepath}")
    
    elif choice == "0":
        print("👋 Görüşmek üzere!")
    else:
        print("❌ Geçersiz seçim!")