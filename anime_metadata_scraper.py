# anime_metadata_scraper.py
import requests
from bs4 import BeautifulSoup
import json
import time
import os
from typing import List, Dict, Optional
from supabase import create_client, Client

class AnimeMetadataScraper:
    """Sadece anime bilgilerini (metadata) çeken scraper"""
    
    def __init__(self, supabase_url: str = None, supabase_key: str = None):
        # Supabase
        self.supabase = None
        if supabase_url and supabase_key:
            self.supabase = create_client(supabase_url, supabase_key)
        
        # HTTP session
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "tr-TR,tr;q=0.9"
        })
        
        # Cache
        self.cache = {}
        
        # Çıktı
        self.output_dir = "anime_metadata"
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"📁 Klasör oluşturuldu: {self.output_dir}")
    
    def sanitize_filename(self, filename: str) -> str:
        """Dosya adı temizle"""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '')
        return filename.replace(' ', '_').lower()[:200]
    
    def get_anime_list(self, list_url: str, max_pages: int = 5) -> List[Dict]:
        """
        Anime listesi sayfasından tüm animeleri çeker
        
        Args:
            list_url: Liste sayfası URL'i (örn: https://turkanime.co/anime-listesi)
            max_pages: Maksimum sayfa sayısı
        """
        all_animes = []
        
        for page in range(1, max_pages + 1):
            try:
                # URL'e sayfa parametresi ekle
                if '?' in list_url:
                    page_url = f"{list_url}&sayfa={page}"
                else:
                    page_url = f"{list_url}?sayfa={page}"
                
                print(f"📡 Sayfa {page} çekiliyor: {page_url}")
                
                response = self.session.get(page_url, timeout=15)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Anime kartlarını bul
                # ÖNEMLİ: CSS seçiciyi sitenize göre ayarlayın! 
                cards = soup.select('.anime-card, .item, .grid-item, article')
                
                if not cards:
                    print(f"⚠️ Sayfa {page}'de anime bulunamadı")
                    break
                
                for card in cards:
                    anime = self.parse_anime_card(card)
                    if anime:
                        all_animes.append(anime)
                
                print(f"  ✅ {len(cards)} anime bulundu")
                
                time.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                print(f"❌ Sayfa {page} hatası: {e}")
                break
        
        print(f"\n✅ Toplam {len(all_animes)} anime çekildi")
        return all_animes
    
    def parse_anime_card(self, card) -> Optional[Dict]:
        """Liste sayfasındaki anime kartından bilgi çıkarır"""
        try:
            # Başlık
            title_elem = card.select_one('h2, h3, .title, .anime-title, a[title]')
            title = None
            if title_elem:
                title = title_elem.get('title') or title_elem.text.strip()
            
            # Link
            link_elem = card.select_one('a')
            url = link_elem.get('href') if link_elem else None
            
            # Poster
            img_elem = card.select_one('img')
            poster = None
            if img_elem:
                poster = img_elem.get('src') or img_elem.get('data-src') or img_elem.get('data-lazy-src')
            
            if not title or not url:
                return None
            
            return {
                'title': title,
                'url': url if url.startswith('http') else None,
                'poster_url': poster if poster and poster.startswith('http') else None
            }
            
        except Exception as e:
            return None
    
    def get_anime_details(self, anime_url: str) -> Optional[Dict]:
        """
        Anime detay sayfasından tam bilgileri çeker
        """
        try:
            print(f"📡 Detaylar çekiliyor: {anime_url}")
            
            response = self.session.get(anime_url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response. content, 'html.parser')
            
            # ===== BAŞLIK =====
            title_elem = soup.select_one('h1.anime-title, .detail-title, h1')
            title = title_elem.text.strip() if title_elem else "Unknown"
            
            # ===== ORİJİNAL BAŞLIK (JAPONCA) =====
            original_elem = soup.select_one('.original-title, .japanese-title, [itemprop="alternateName"]')
            original_title = original_elem.text.strip() if original_elem else title
            
            # ===== AÇIKLAMA =====
            desc_elem = soup.select_one('.synopsis, .description, .anime-desc, [itemprop="description"]')
            description = desc_elem.text.strip() if desc_elem else ""
            
            # ===== POSTER =====
            poster_elem = soup.select_one('.anime-poster img, .detail-poster img, [itemprop="image"]')
            poster_url = None
            if poster_elem:
                poster_url = poster_elem.get('src') or poster_elem.get('data-src')
            
            # ===== ARKA PLAN =====
            bg_elem = soup.select_one('.anime-background, .detail-bg, . cover-image')
            background_url = None
            if bg_elem:
                if bg_elem.name == 'img':
                    background_url = bg_elem.get('src')
                else:
                    style = bg_elem.get('style', '')
                    import re
                    match = re.search(r'url\(["\']? ([^"\')]+)["\']?\)', style)
                    if match:
                        background_url = match.group(1)
            
            if not background_url:
                background_url = poster_url
            
            # ===== TÜRLER/GENRE =====
            genre_elems = soup.select('.genre-tag, .anime-genre a, [itemprop="genre"]')
            genres = [g.text.strip() for g in genre_elems] if genre_elems else []
            genres_str = " / ".join(genres) if genres else None
            
            # ===== PUAN/RATING =====
            rating_elem = soup.select_one('.rating, .score, .anime-rating, [itemprop="ratingValue"]')
            rating = 0.0
            if rating_elem:
                try:
                    rating_text = rating_elem.text.strip().replace(',', '.')
                    rating = float(rating_text)
                except:
                    pass
            
            # ===== YIL =====
            year_elem = soup.select_one('.year, .anime-year, [itemprop="datePublished"]')
            year = None
            if year_elem:
                try:
                    year_text = year_elem.text.strip()
                    import re
                    year_match = re.search(r'(19|20)\d{2}', year_text)
                    if year_match:
                        year = int(year_match.group(0))
                except:
                    pass
            
            # ===== TOPLAM BÖLÜM =====
            ep_elem = soup.select_one('.episode-count, .total-episodes, [itemprop="numberOfEpisodes"]')
            total_episodes = 0
            if ep_elem:
                try:
                    ep_text = ep_elem.text.strip()
                    import re
                    ep_match = re.search(r'\d+', ep_text)
                    if ep_match:
                        total_episodes = int(ep_match.group(0))
                except:
                    pass
            
            # ===== STÜDYO =====
            studio_elem = soup.select_one('.studio, . anime-studio, [itemprop="productionCompany"]')
            studio = studio_elem.text.strip() if studio_elem else None
            
            # ===== DURUM =====
            status_elem = soup.select_one('.status, .anime-status')
            status = status_elem. text.strip() if status_elem else "Unknown"
            
            # ===== TİP (TV/Movie/OVA) =====
            type_elem = soup.select_one('.type, .anime-type')
            anime_type = type_elem.text.strip() if type_elem else "TV"
            
            # ===== SÜRE =====
            duration_elem = soup.select_one('.duration, .episode-duration')
            duration = "24 dakika"
            if duration_elem:
                duration = duration_elem.text.strip()
            
            # ===== YAYIN TARİHİ =====
            release_elem = soup.select_one('.release-date, .aired, [itemprop="datePublished"]')
            release_date = release_elem.text.strip() if release_elem else None
            
            print(f"✅ Anime: {title}")
            print(f"   Genre: {genres_str}")
            print(f"   Bölüm: {total_episodes}")
            print(f"   Puan: {rating}")
            
            return {
                'title': title,
                'original_title': original_title,
                'description': description,
                'poster_url': poster_url,
                'background_url': background_url,
                'genres': genres_str,
                'rating': rating,
                'year': year,
                'total_episodes': total_episodes,
                'studio': studio,
                'status': status,
                'type': anime_type,
                'duration': duration,
                'release_date': release_date,
                'source_url': anime_url
            }
            
        except Exception as e:
            print(f"❌ Detay hatası: {e}")
            return None
    
    def get_episode_list(self, anime_url: str) -> List[Dict]:
        """Anime sayfasından bölüm listesini çeker"""
        try:
            response = self.session.get(anime_url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Bölüm listesi seçici (sitenize göre ayarlayın!)
            ep_items = soup.select('.episode-item, .bolum-item, .episode-list li, .episode')
            
            episodes = []
            for item in ep_items:
                # Bölüm numarası
                ep_num_elem = item.select_one('.episode-number, .bolum-no, .ep-num')
                ep_num = None
                if ep_num_elem:
                    try:
                        ep_num = int(ep_num_elem.text.strip(). replace('. ', '').replace('Bölüm', '').strip())
                    except:
                        pass
                
                # Eğer numarayı bulamadıysak, link'ten çıkarmayı dene
                if not ep_num:
                    link = item.select_one('a')
                    if link:
                        import re
                        match = re.search(r'bolum-(\d+)|episode-(\d+)|ep-(\d+)', link.get('href', ''))
                        if match:
                            ep_num = int(match.group(1) or match.group(2) or match.group(3))
                
                # Başlık
                title_elem = item.select_one('.episode-title, .bolum-baslik, a')
                ep_title = title_elem.text.strip() if title_elem else f"Bölüm {ep_num}"
                
                # Link
                link_elem = item.select_one('a')
                ep_url = link_elem.get('href') if link_elem else None
                
                # Thumbnail
                thumb_elem = item.select_one('img')
                thumbnail = None
                if thumb_elem:
                    thumbnail = thumb_elem.get('src') or thumb_elem.get('data-src')
                
                # Tarih
                date_elem = item.select_one('.date, .episode-date, .bolum-tarih')
                release_date = date_elem.text.strip() if date_elem else None
                
                if ep_num and ep_url:
                    episodes.append({
                        'episode_number': ep_num,
                        'title': ep_title,
                        'url': ep_url if ep_url.startswith('http') else None,
                        'thumbnail_url': thumbnail if thumbnail and thumbnail.startswith('http') else None,
                        'release_date': release_date
                    })
            
            print(f"📺 {len(episodes)} bölüm bulundu")
            return episodes
            
        except Exception as e:
            print(f"❌ Bölüm listesi hatası: {e}")
            return []
    
    def save_to_json(self, data: Dict, anime_slug: str) -> str:
        """Metadata'yı JSON'a kaydet"""
        filename = f"{self.sanitize_filename(anime_slug)}_metadata.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"💾 Kaydedildi: {filepath}")
        return filepath
    
    def save_to_supabase(self, anime_data: Dict, episodes: List[Dict] = None) -> Optional[int]:
        """Anime'yi Supabase'e kaydet"""
        if not self.supabase:
            print("⚠️ Supabase bağlantısı yok")
            return None
        
        try:
            # Anime ekle/güncelle
            result = self.supabase.table('animes').upsert({
                'title': anime_data['title'],
                'original_title': anime_data['original_title'],
                'description': anime_data['description'],
                'poster_url': anime_data['poster_url'],
                'background_url': anime_data['background_url'],
                'genres': anime_data['genres'],
                'rating': anime_data['rating'],
                'year': anime_data['year'],
                'total_episodes': anime_data['total_episodes'],
                'studio': anime_data['studio'],
                'status': anime_data['status'],
                'type': anime_data['type'],
                'duration': anime_data['duration'],
                'release_date': anime_data['release_date']
            }, on_conflict='title').execute()
            
            anime_id = result.data[0]['id']
            print(f"✅ Anime kaydedildi (ID: {anime_id})")
            
            # Bölümleri ekle
            if episodes:
                # Sezon oluştur
                season_result = self.supabase.table('seasons').upsert({
                    'anime_id': anime_id,
                    'season_number': 1,
                    'title': 'Sezon 1'
                }, on_conflict='anime_id,season_number').execute()
                
                season_id = season_result.data[0]['id']
                
                # Bölümleri ekle
                for ep in episodes:
                    self.supabase.table('episodes').upsert({
                        'season_id': season_id,
                        'episode_number': ep['episode_number'],
                        'title': ep['title'],
                        'thumbnail_url': ep['thumbnail_url'],
                        'release_date': ep['release_date'],
                        'duration': 24
                    }, on_conflict='season_id,episode_number').execute()
                
                print(f"✅ {len(episodes)} bölüm kaydedildi")
            
            return anime_id
            
        except Exception as e:
            print(f"❌ Supabase kayıt hatası: {e}")
            return None


# ===== KULLANIM ÖRNEĞİ =====
if __name__ == "__main__":
    SUPABASE_URL = "https://your-project.supabase.co"
    SUPABASE_KEY = "your-anon-key"
    
    scraper = AnimeMetadataScraper(SUPABASE_URL, SUPABASE_KEY)
    
    print("""
╔═══════════════════════════════════════╗
║   📚 ANIME METADATA SCRAPER          ║
╚═══════════════════════════════════════╝
    """)
    
    print("\n📋 Kullanım Modu:\n")
    print("1.🔗 Tek anime URL'den bilgi çek")
    print("2.📋 Anime listesinden toplu çek")
    print("0.❌ Çıkış\n")
    
    choice = input("Seçiminiz (0-2): ").strip()
    
    if choice == "1":
        anime_url = input("\n🔗 Anime URL'ini girin: ").strip()
        
        if not anime_url:
            print("❌ URL boş olamaz!")
            exit(1)
        
        # Anime detaylarını çek
        details = scraper.get_anime_details(anime_url)
        
        if details:
            # Bölüm listesini çek
            episodes = scraper.get_episode_list(anime_url)
            
            # JSON'a kaydet
            slug = input("\nAnime slug girin (örn: spy-family): ").strip()
            data = {
                'anime': details,
                'episodes': episodes
            }
            scraper.save_to_json(data, slug)
            
            # Supabase'e kaydet
            save_db = input("\nSupabase'e kaydetmek ister misiniz? (e/h): ").strip().lower()
            if save_db == 'e':
                scraper.save_to_supabase(details, episodes)
        else:
            print("❌ Anime detayları alınamadı!")
    
    elif choice == "2":
        list_url = input("\n🔗 Liste sayfası URL'i: ").strip()
        max_pages = int(input("📄 Maksimum sayfa sayısı: ").strip() or "3")
        
        # Liste çek
        anime_list = scraper.get_anime_list(list_url, max_pages)
        
        if not anime_list:
            print("❌ Anime listesi alınamadı!")
            exit(1)
        
        print(f"\n✅ {len(anime_list)} anime bulundu")
        
        # Her anime için detay çek
        for i, anime in enumerate(anime_list[:10], 1):  # İlk 10 anime
            print(f"\n[{i}/{len(anime_list[:10])}] {anime['title']}")
            
            details = scraper.get_anime_details(anime['url'])
            if details:
                episodes = scraper.get_episode_list(anime['url'])
                
                slug = scraper.sanitize_filename(anime['title'])
                data = {'anime': details, 'episodes': episodes}
                scraper.save_to_json(data, slug)
                
                # Supabase'e kaydet
                scraper.save_to_supabase(details, episodes)
            
            time.sleep(2)  # Rate limiting
        
        print(f"\n✅ İşlem tamamlandı!")
    
    elif choice == "0":
        print("👋 Görüşmek üzere!")
    else:
        print("❌ Geçersiz seçim!")