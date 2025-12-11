# seicode_complete_scraper.py
import requests
import json
import time
import os
from typing import List, Dict, Optional
from datetime import datetime

class SeiCodeCompleteScraper:
    """SeiCode API'sinden metadata + video kaynakları çeken tam scraper"""
    
    def __init__(self):
        self.base_url = "https://next-api.seicode.net"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.9,tr;q=0.8"
        })
        self.cache = {}
        
        # Çıktı klasörü
        self.output_dir = "seicode_complete"
        if not os.path. exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"📁 Klasör oluşturuldu: {self.output_dir}")
    
    def sanitize_filename(self, filename: str) -> str:
        """Dosya adı için güvenli string"""
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '')
        filename = filename.replace(' ', '_').lower()
        return filename[:200] if len(filename) > 200 else filename
    
    def fetch_anime_by_slug(self, slug: str) -> Optional[Dict]:
        """
        Direkt slug ile anime verilerini çeker
        
        Args:
            slug: Anime slug'ı (örn: 'ruri-rocks', 'spy-family')
        
        Returns:
            Dict: Anime verisi veya None
        """
        try:
            cache_key = f"anime_{slug}"
            
            # Cache kontrolü
            if cache_key in self.cache:
                print(f"📦 Cache'den alınıyor: {slug}")
                return self.cache[cache_key]
            
            # API'den çek
            url = f"{self.base_url}/anime/{slug}"
            print(f"📡 Çekiliyor: {url}")
            
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            data = response.json()
            self.cache[cache_key] = data
            
            # İstatistikler
            title = data.get('english') or data.get('japanese', 'Unknown')
            print(f"✅ Anime bulundu: {title}")
            
            # Video sayısı
            total_videos = 0
            seasons = data.get('seasons', [])
            for season in seasons:
                for episode in season.get('episodes', []):
                    video_links = episode.get('video_links', {})
                    total_videos += len(video_links)
            
            print(f"   📺 Sezon: {len(seasons)}")
            print(f"   🎥 Toplam video: {total_videos}")
            
            return data
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                print(f"❌ Anime bulunamadı: {slug}")
                print(f"   Kontrol edin: {self.base_url}/anime/{slug}")
            else:
                print(f"❌ HTTP {e.response.status_code} hatası")
            return None
        except Exception as e:
            print(f"❌ Hata: {e}")
            return None
    
    def extract_metadata(self, anime_data: Dict) -> Dict:
        """API yanıtından metadata çıkarır"""
        try:
            # ===== BAŞLIK =====
            title = (
                anime_data.get('english') or 
                anime_data.get('title') or 
                anime_data.get('name') or
                anime_data.get('japanese') or 
                'Unknown'
            )
            
            # ===== ORİJİNAL BAŞLIK =====
            original_title = (
                anime_data.get('japanese') or 
                anime_data.get('romaji') or
                title
            )
            
            # ===== AÇIKLAMA =====
            description = (
                anime_data.get('summary') or
                anime_data.get('description') or
                anime_data.get('overview') or
                anime_data.get('synopsis') or
                ''
            )
            
            # ===== GÖRSELLER =====
            pictures = anime_data.get('pictures', {})
            
            poster_url = (
                pictures.get('avatar') or
                pictures.get('poster') or
                pictures.get('large') or
                pictures.get('medium') or
                pictures.get('image') or
                anime_data.get('image') or
                None
            )
            
            background_url = (
                pictures.get('banner') or
                pictures.get('backdrop') or
                pictures.get('background') or
                pictures.get('cover') or
                poster_url
            )
            
            # ===== YIL =====
            year = None
            first_air_date = anime_data.get('firstAirDate') or anime_data.get('releaseDate')
            
            if first_air_date:
                try:
                    if isinstance(first_air_date, str):
                        year = int(first_air_date[:4])
                    else:
                        year = first_air_date
                except:
                    pass
            
            if not year:
                year = anime_data.get('year')
            
            # ===== TÜRLER =====
            genres = anime_data.get('genres', [])
            if isinstance(genres, str):
                genres = [genres]
            genres_str = ' / '.join(genres) if genres else None
            
            # ===== PUAN =====
            rating = (
                anime_data.get('tmdbScore') or 
                anime_data.get('rating') or 
                anime_data.get('score') or
                0.0
            )
            
            # ===== TOPLAM BÖLÜM =====
            total_episodes = (
                anime_data.get('numberOfEpisodes') or 
                anime_data.get('episodes') or 
                anime_data.get('episode_count') or
                0
            )
            
            # ===== SÜRE =====
            episode_runtime = anime_data.get('episodeRuntime') or anime_data.get('duration') or 24
            duration = f"{episode_runtime} dakika"
            
            # ===== STÜDYO =====
            production_companies = anime_data.get('productionCompanies', [])
            if production_companies:
                studio = ', '.join([c.get('name', '') for c in production_companies[:2]])
            else:
                studio = anime_data.get('studio') or None
            
            # ===== DURUM =====
            status = anime_data.get('status') or 'Unknown'
            
            # ===== TİP =====
            anime_type = anime_data.get('type') or 'TV'
            
            # ===== EXTERNAL IDs =====
            tmdb_id = anime_data.get('tmdbID') or anime_data.get('tmdb_id')
            mal_ids = anime_data.get('malIDs', [])
            mal_id = mal_ids[0] if mal_ids else None
            
            # ===== SLUG =====
            slug = anime_data.get('slug')
            
            metadata = {
                'title': title,
                'original_title': original_title,
                'description': description,
                'poster_url': poster_url,
                'background_url': background_url,
                'year': year,
                'genres': genres_str,
                'rating': rating,
                'total_episodes': total_episodes,
                'duration': duration,
                'studio': studio,
                'status': status,
                'type': anime_type,
                'release_date': first_air_date,
                'homepage': anime_data.get('homepage'),
                'tmdb_id': tmdb_id,
                'mal_id': mal_id,
                'slug': slug
            }
            
            return metadata
            
        except Exception as e:
            print(f"❌ Metadata çıkarma hatası: {e}")
            return {}
    
    def extract_episodes_with_videos(self, anime_data: Dict, season_number: int = None) -> List[Dict]:
        """
        Bölüm bilgilerini + video kaynaklarını çıkarır
        
        Args:
            anime_data: API'den gelen anime verisi
            season_number: Belirli bir sezon (None ise tüm sezonlar)
        
        Returns:
            List[Dict]: Bölüm verileri
        """
        try:
            all_episodes = []
            seasons = anime_data.get('seasons', [])
            
            if not seasons:
                print("⚠️ Sezon bilgisi bulunamadı")
                return []
            
            # Metadata'dan poster al (bölüm thumbnail yoksa kullanılacak)
            metadata = self.extract_metadata(anime_data)
            default_poster = metadata.get('poster_url')
            
            for season in seasons:
                current_season = season.get('season_number')
                
                # Eğer belirli bir sezon istendiyse filtrele
                if season_number is not None and current_season != season_number:
                    continue
                
                episodes = season.get('episodes', [])
                
                for ep in episodes:
                    ep_num = ep.get('episode_number')
                    
                    # Bölüm bilgileri
                    episode_title = (
                        ep.get('title') or 
                        ep.get('name') or
                        f"Episode {ep_num}"
                    )
                    
                    episode_description = (
                        ep.get('description') or 
                        ep.get('overview') or
                        ep.get('synopsis') or
                        f"Episode {ep_num}"
                    )
                    
                    episode_thumbnail = (
                        ep.get('thumbnail_url') or 
                        ep.get('thumbnail') or 
                        ep.get('still_path') or
                        ep.get('image') or
                        default_poster
                    )
                    
                    episode_date = ep.get('release_date') or ep.get('air_date')
                    
                    # Video kaynakları
                    video_sources = []
                    video_links = ep.get('video_links', {})
                    
                    for provider_name, video_url in video_links.items():
                        # Provider'dan kaynak ismini belirle
                        source_name = self.identify_source_from_provider(provider_name, video_url)
                        
                        # Kalite belirleme (provider adından veya URL'den)
                        quality = self.extract_quality_from_url(video_url, provider_name)
                        
                        video_sources.append({
                            'source_name': source_name,
                            'video_url': video_url,
                            'quality': quality,
                            'provider': provider_name,
                            'language': 'tr'  # Varsayılan Türkçe
                        })
                    
                    # Bölüm verisi
                    episode_data = {
                        'season_number': current_season,
                        'episode_number': ep_num,
                        'title': episode_title,
                        'description': episode_description,
                        'thumbnail_url': episode_thumbnail,
                        'release_date': episode_date,
                        'duration': 24,
                        'video_sources': video_sources
                    }
                    
                    all_episodes.append(episode_data)
            
            print(f"📺 {len(all_episodes)} bölüm çıkarıldı")
            
            # Video istatistikleri
            total_videos = sum(len(ep['video_sources']) for ep in all_episodes)
            print(f"🎥 Toplam {total_videos} video kaynağı")
            
            return all_episodes
            
        except Exception as e:
            print(f"❌ Bölüm çıkarma hatası: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def identify_source_from_provider(self, provider: str, url: str) -> str:
        """Provider adından veya URL'den kaynak belirler"""
        provider_lower = provider.lower()
        url_lower = url.lower()
        
        # TAU
        if 'tau' in provider_lower or 'tau' in url_lower:
            return 'tau'
        
        # OK.RU (Odnoklassniki)
        elif 'ok' in provider_lower or 'ok.ru' in url_lower or 'odnoklassniki' in url_lower:
            return 'okru'
        
        # Mail.RU
        elif 'mail' in provider_lower or 'mail.ru' in url_lower:
            return 'mailru'
        
        # Google Drive
        elif 'drive' in provider_lower or 'drive. google' in url_lower or 'docs.google' in url_lower:
            return 'gdrive'
        
        # Sibnet
        elif 'sibnet' in provider_lower or 'sibnet' in url_lower:
            return 'sibnet'
        
        # YouTube
        elif 'youtube' in provider_lower or 'youtube.com' in url_lower or 'youtu.be' in url_lower:
            return 'youtube'
        
        # Dailymotion
        elif 'dailymotion' in provider_lower or 'dailymotion' in url_lower:
            return 'dailymotion'
        
        # Vimeo
        elif 'vimeo' in provider_lower or 'vimeo' in url_lower:
            return 'vimeo'
        
        # Fembed
        elif 'fembed' in provider_lower or 'fembed' in url_lower:
            return 'fembed'
        
        # Streamtape
        elif 'streamtape' in provider_lower or 'streamtape' in url_lower:
            return 'streamtape'
        
        # Varsayılan
        else:
            return 'other'
    
    def extract_quality_from_url(self, url: str, provider: str = '') -> str:
        """URL veya provider'dan kalite bilgisi çıkarır"""
        text = (url + ' ' + provider).lower()
        
        if '1080' in text or 'fhd' in text:
            return '1080p'
        elif '720' in text or 'hd' in text:
            return '720p'
        elif '480' in text:
            return '480p'
        elif '360' in text:
            return '360p'
        else:
            return '1080p'  # Varsayılan
    
    def scrape_complete(self, slug: str, season: int = None, fansub_id: int = 1) -> Optional[Dict]:
        """
        Tam veri çekme: Metadata + Bölümler + Video kaynakları
        
        Args:
            slug: Anime slug'ı (örn: 'ruri-rocks')
            season: Belirli bir sezon (None ise tümü)
            fansub_id: Fansub ID (Supabase için)
        
        Returns:
            Dict: Formatlanmış veri
        """
        try:
            # 1.API'den veriyi çek
            anime_data = self.fetch_anime_by_slug(slug)
            
            if not anime_data:
                return None
            
            # 2.Metadata çıkar
            print("\n📦 Metadata çıkarılıyor...")
            metadata = self. extract_metadata(anime_data)
            
            # 3.Bölümleri + videoları çıkar
            print("\n📺 Bölümler ve video kaynakları çıkarılıyor...")
            episodes = self.extract_episodes_with_videos(anime_data, season)
            
            # 4.  Formatla
            result = {
                'anime': metadata,
                'episodes': episodes,
                'fansub_id': fansub_id,
                'scraped_at': datetime.now().isoformat(),
                'source': 'seicode-api'
            }
            
            # İstatistikler
            print(f"\n📊 Özet:")
            print(f"  🎬 Anime: {metadata['title']}")
            print(f"  📝 Açıklama: {'✅ VAR' if metadata['description'] else '❌ YOK'}")
            print(f"  🖼️  Poster: {'✅ VAR' if metadata['poster_url'] else '❌ YOK'}")
            print(f"  🎨 Banner: {'✅ VAR' if metadata['background_url'] else '❌ YOK'}")
            print(f"  📺 Bölüm: {len(episodes)}")
            
            total_videos = sum(len(ep['video_sources']) for ep in episodes)
            print(f"  🎥 Video: {total_videos}")
            
            if episodes:
                first_ep = episodes[0]
                print(f"\n  📌 İlk Bölüm Örneği:")
                print(f"     Başlık: {first_ep['title']}")
                print(f"     Video sayısı: {len(first_ep['video_sources'])}")
                if first_ep['video_sources']:
                    first_video = first_ep['video_sources'][0]
                    print(f"     İlk video: {first_video['source_name']} ({first_video['quality']})")
            
            return result
            
        except Exception as e:
            print(f"❌ Scraping hatası: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def save_to_json(self, data: Dict, slug: str) -> str:
        """Veriyi JSON dosyasına kaydet"""
        try:
            filename = f"{self.sanitize_filename(slug)}_complete.json"
            filepath = os.path.join(self.output_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            print(f"\n💾 Kaydedildi: {filepath}")
            
            # Dosya boyutu
            size_kb = os.path.getsize(filepath) / 1024
            print(f"   Boyut: {size_kb:.2f} KB")
            
            return filepath
            
        except Exception as e:
            print(f"❌ Kaydetme hatası: {e}")
            return None
    
    def get_all_anime_slugs(self, max_pages: int = 5) -> List[str]:
        """Tüm anime slug'larını listele"""
        try:
            all_slugs = []
            print(f"📡 Anime listesi çekiliyor ({max_pages} sayfa)...")
            
            for page in range(1, max_pages + 1):
                response = self.session.get(
                    f"{self.base_url}/anime? page={page}", 
                    timeout=10
                )
                response.raise_for_status()
                
                data = response.json()
                animes = data.get('animes', [])
                total_pages = data.get('totalPages', 1)
                
                for anime in animes:
                    slug = anime.get('slug')
                    if slug:
                        all_slugs.append(slug)
                
                print(f"  ✅ Sayfa {page}/{total_pages}: {len(animes)} anime")
                
                if page >= total_pages:
                    break
                
                time.sleep(0.5)
            
            print(f"\n✅ Toplam {len(all_slugs)} anime slug'ı bulundu")
            return all_slugs
            
        except Exception as e:
            print(f"❌ Liste hatası: {e}")
            return []
    
    def batch_scrape(self, slugs: List[str], fansub_id: int = 1, delay: float = 1.0):
        """Toplu scraping"""
        results = {
            'success': [],
            'failed': []
        }
        
        total = len(slugs)
        
        for i, slug in enumerate(slugs, 1):
            print(f"\n{'='*60}")
            print(f"[{i}/{total}] İşleniyor: {slug}")
            print(f"{'='*60}")
            
            try:
                data = self.scrape_complete(slug, fansub_id=fansub_id)
                
                if data:
                    filepath = self.save_to_json(data, slug)
                    results['success'].append({
                        'slug': slug,
                        'file': filepath
                    })
                else:
                    results['failed'].append({
                        'slug': slug,
                        'error': 'No data returned'
                    })
                
            except Exception as e:
                print(f"❌ Hata: {e}")
                results['failed'].append({
                    'slug': slug,
                    'error': str(e)
                })
            
            # Rate limiting
            if i < total:
                time.sleep(delay)
        
        # Özet
        print(f"\n{'='*60}")
        print(f"📊 TOPLU SCRAPING ÖZETİ")
        print(f"{'='*60}")
        print(f"✅ Başarılı: {len(results['success'])}")
        print(f"❌ Başarısız: {len(results['failed'])}")
        
        if results['failed']:
            print(f"\n❌ Başarısız olanlar:")
            for item in results['failed']:
                print(f"   - {item['slug']}: {item['error']}")
        
        return results


# ===== KULLANIM =====
if __name__ == "__main__":
    scraper = SeiCodeCompleteScraper()
    
    print("""
╔═══════════════════════════════════════╗
║   🎯 SEICODE COMPLETE SCRAPER        ║
║   Metadata + Video Sources           ║
╚═══════════════════════════════════════╝
    """)
    
    print("\n📋 Kullanım Modu:\n")
    print("1. 🔗 Tek anime scrape (slug ile)")
    print("2. 📋 Toplu scrape (liste)")
    print("3. 🔍 Slug listesi göster")
    print("0. ❌ Çıkış\n")
    
    choice = input("Seçiminiz (0-3): ").strip()
    
    if choice == "1":
        # Tek anime
        slug = input("\n📝 Anime slug'ını girin (örn: ruri-rocks): ").strip()
        
        if not slug:
            print("❌ Slug boş olamaz!")
            exit(1)
        
        season = input("📅 Sezon numarası (Enter = tümü): ").strip()
        season_num = int(season) if season else None
        
        fansub_id = input("🔰 Fansub ID (varsayılan: 1): ").strip() or "1"
        
        # Scrape
        data = scraper.scrape_complete(slug, season=season_num, fansub_id=int(fansub_id))
        
        if data:
            # Kaydet
            scraper.save_to_json(data, slug)
        else:
            print("\n❌ Veri çekilemedi!")
    
    elif choice == "2":
        # Toplu scrape
        print("\n📋 Toplu scraping...")
        
        # Slug'ları al
        max_pages = int(input("📄 Kaç sayfa listelensin? (varsayılan: 3): ").strip() or "3")
        all_slugs = scraper.get_all_anime_slugs(max_pages)
        
        if not all_slugs:
            print("❌ Slug bulunamadı!")
            exit(1)
        
        # İlk 20'yi göster
        print(f"\nİlk 50 anime:")
        for i, slug in enumerate(all_slugs[:50], 1):
            print(f"  {i}.{slug}")
        
        # Kaç tanesini scrape etmek istediğini sor
        count = input(f"\nKaç anime scrape edilsin? (max {len(all_slugs)}): ").strip()
        count = int(count) if count else 10
        
        fansub_id = input("🔰 Fansub ID (varsayılan: 1): ").strip() or "1"
        
        # Scrape
        selected_slugs = all_slugs[:count]
        results = scraper.batch_scrape(selected_slugs, fansub_id=int(fansub_id), delay=1.0)
        
        # Sonuçları kaydet
        summary_file = os.path.join(scraper.output_dir, "_batch_summary.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Özet kaydedildi: {summary_file}")
    
    elif choice == "3":
        # Slug listesi
        max_pages = int(input("\n📄 Kaç sayfa?  (varsayılan: 5): ").strip() or "5")
        slugs = scraper.get_all_anime_slugs(max_pages)
        
        print(f"\n✅ {len(slugs)} anime bulundu:\n")
        for i, slug in enumerate(slugs, 1):
            print(f"{i}.{slug}")
    
    elif choice == "0":
        print("\n👋 Görüşmek üzere!")
    
    else:
        print("\n❌ Geçersiz seçim!")