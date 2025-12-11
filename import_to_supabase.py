import json
from supabase import create_client, Client
import os
import sys
import glob
from datetime import datetime

# Supabase ayarları
SUPABASE_URL = "https://keeundopxvrmnapbjlmo.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImtlZXVuZG9weHZybW5hcGJqbG1vIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjQ5MTc2ODMsImV4cCI6MjA4MDQ5MzY4M30.EWDJW7lCwIcrJKmoFZYMQC6EJ9fsXqG1onUhcEjMOEg"

# Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def import_anime_data(json_file_path):
    """JSON dosyasından anime verilerini Supabase'e aktarır"""
    try: 
        # 1.JSON dosyasını oku
        print(f"📂 JSON dosyası okunuyor: {json_file_path}")
        
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"✅ JSON başarıyla okundu")
        print(f"🎬 Anime: {data['anime']['title']}")
        
        # Kullanıcıdan onay al
        confirm = input(f"\n⚠️ '{data['anime']['title']}' anime'sini eklemek istediğinizden emin misiniz? (e/h): ").strip().lower()
        
        if confirm != 'e':
            print("❌ İşlem iptal edildi")
            return {"success": False, "error": "Kullanıcı iptal etti"}
        
        # 2. Anime'nin zaten var olup olmadığını kontrol et
        print(f"\n🔍 Anime veritabanında kontrol ediliyor...")
        existing_anime = supabase.table('animes').select('id, title').eq('title', data['anime']['title']).execute()
        
        if existing_anime.data:
            print(f"⚠️ Bu anime zaten mevcut!  (ID: {existing_anime.data[0]['id']})")
            overwrite = input("Yine de devam etmek istiyor musunuz? (e/h): ").strip().lower()
            if overwrite != 'e': 
                print("❌ İşlem iptal edildi")
                return {"success": False, "error": "Anime zaten mevcut"}
        
        # 3.Anime ekle
        print(f"\n📺 Anime ekleniyor...")
        
        anime_insert_data = {
            "title":  data['anime']['title'],
            "original_title": data['anime'].get('original_title'),
            "description": data['anime'].get('description'),
            "poster_url": data['anime'].get('poster_url'),
            "background_url": data['anime'].get('background_url'),
            "year": data['anime'].get('year'),
            "genres": data['anime'].get('genres'),
            "rating": data['anime'].get('rating'),
            "total_episodes": data['anime'].get('total_episodes'),
            "duration": data['anime'].get('duration'),
            "studio":  data['anime'].get('studio'),
            "release_date": data['anime'].get('release_date')
        }
        
        # Null değerleri temizle
        anime_insert_data = {k: v for k, v in anime_insert_data.items() if v is not None}
        
        anime_response = supabase.table('animes').insert(anime_insert_data).execute()
        
        if not anime_response.data:
            raise Exception("Anime eklenemedi")
        
        anime_id = anime_response.data[0]['id']
        print(f"✅ Anime eklendi (ID: {anime_id})")
        
        # 4.Season ekle
        print(f"\n📅 Sezon ekleniyor...")
        
        season_response = supabase.table('seasons').insert({
            "anime_id": anime_id,
            "season_number":  data['season']['season_number']
        }).execute()
        
        if not season_response.data:
            raise Exception("Sezon eklenemedi")
        
        season_id = season_response.data[0]['id']
        print(f"✅ Sezon eklendi (ID: {season_id})")
        
        # 5.Bölümleri ekle
        print(f"\n📺 {len(data['episodes'])} bölüm ekleniyor.. .\n")
        
        episode_count = 0
        video_source_count = 0
        skipped_episodes = []
        
        for ep_data in data['episodes']:
            ep_num = ep_data['episode_number']
            
            # Bölümü ekle
            episode_insert = {
                "season_id": season_id,
                "episode_number": ep_num,
                "title": ep_data. get('title'),
                "description": ep_data.get('description'),
                "thumbnail_url": ep_data.get('thumbnail_url'),
                "release_date": ep_data.get('release_date')
            }
            
            # Null değerleri temizle
            episode_insert = {k: v for k, v in episode_insert.items() if v is not None}
            
            try:
                episode_response = supabase.table('episodes').insert(episode_insert).execute()
                
                if not episode_response.data:
                    print(f"  ⚠️ Bölüm {ep_num} eklenemedi")
                    skipped_episodes.append(ep_num)
                    continue
                
                episode_id = episode_response.data[0]['id']
                episode_count += 1
                
                # Video kaynaklarını kontrol et
                video_sources = ep_data.get('video_sources', [])
                
                if not video_sources: 
                    print(f"  ⚠️ Bölüm {ep_num}:  Video kaynağı yok")
                    continue
                
                print(f"  📺 Bölüm {ep_num} eklendi (ID: {episode_id}) - {len(video_sources)} video kaynağı")
                
                # Video kaynaklarını ekle
                for source in video_sources:
                    video_url = source.get('video_url')
                    
                    if not video_url:
                        print(f"    ⚠️ Video URL boş, atlanıyor")
                        continue
                    
                    source_insert = {
                        "episode_id": episode_id,
                        "fansub_id": source.get('fansub_id', data.get('fansub_id', 1)),
                        "source_name": source.get('source_name', 'other'),
                        "video_url": video_url,
                        "quality": source.get('quality', '1080p')
                    }
                    
                    # Null değerleri temizle
                    source_insert = {k: v for k, v in source_insert.items() if v is not None}
                    
                    try:
                        supabase.table('video_sources').insert(source_insert).execute()
                        video_source_count += 1
                        print(f"    ✅ Video eklendi:  {source.get('source_name')} ({video_url[: 50]}... )")
                    except Exception as e:
                        print(f"    ❌ Video eklenemedi: {e}")
            
            except Exception as e: 
                print(f"  ❌ Bölüm {ep_num} eklenirken hata: {e}")
                skipped_episodes.append(ep_num)
        
        # 6.Özet
        print(f"\n{'='*60}")
        print(f"✅ İÇE AKTARMA TAMAMLANDI!")
        print(f"{'='*60}")
        print(f"🎬 Anime: {data['anime']['title']}")
        print(f"📅 Sezon: {data['season']['season_number']}")
        print(f"📺 Eklenen bölüm: {episode_count}/{len(data['episodes'])}")
        print(f"🎥 Eklenen video kaynağı: {video_source_count}")
        
        if skipped_episodes: 
            print(f"⚠️ Atlanan bölümler: {', '.join(map(str, skipped_episodes))}")
        
        print(f"{'='*60}")
        
        return {
            "success":  True,
            "anime_id": anime_id,
            "season_id": season_id,
            "episodes_added": episode_count,
            "sources_added": video_source_count,
            "skipped":  skipped_episodes
        }
        
    except Exception as e: 
        print(f"\n❌ HATA: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}

def batch_import_all():
    """seicode_complete/ klasöründeki TÜM JSON dosyalarını sırayla içe aktarır"""
    json_files = glob.glob("seicode_complete/seicode_*.json")
    
    if not json_files:
        print("❌ seicode_complete/ klasöründe JSON dosyası bulunamadı!")
        return
    
    print(f"\n📋 {len(json_files)} adet JSON dosyası bulundu")
    confirm = input(f"⚠️ TÜM dosyaları içe aktarmak istiyor musunuz? (e/h): ").strip().lower()
    
    if confirm != 'e':
        print("❌ İşlem iptal edildi")
        return
    
    results = {
        "success": [],
        "failed": []
    }
    
    for i, json_file in enumerate(json_files, 1):
        print(f"\n{'='*60}")
        print(f"📂 [{i}/{len(json_files)}] İşleniyor: {os.path.basename(json_file)}")
        print(f"{'='*60}")
        
        result = import_anime_data(json_file)
        
        if result['success']:
            results["success"].append(json_file)
        else:
            results["failed"].append((json_file, result. get('error')))
        
        print(f"\n{'='*60}")
        input("⏸️ Devam etmek için Enter'a basın...")
    
    # Toplu özet
    print(f"\n{'='*60}")
    print(f"📊 TOPLU İÇE AKTARMA TAMAMLANDI")
    print(f"{'='*60}")
    print(f"✅ Başarılı: {len(results['success'])}")
    print(f"❌ Başarısız: {len(results['failed'])}")
    
    if results['failed']:
        print(f"\n❌ Başarısız dosyalar:")
        for file, error in results['failed']:
            print(f"  - {os.path.basename(file)}: {error}")

# ===== KULLANIM =====
if __name__ == "__main__":
    print("""
╔═══════════════════════════════════════╗
║   📤 SUPABASE İÇE AKTARMA            ║
╚═══════════════════════════════════════╝
    """)
    
    # Komut satırı argümanı varsa kullan
    if len(sys.argv) > 1:
        if sys.argv[1] == "--all" or sys.argv[1] == "-a":
            # Toplu içe aktarma
            batch_import_all()
            exit(0)
        else:
            json_file = sys.argv[1]
    else:
        # seicode_complete klasöründen oku
        json_files = glob.glob("seicode_complete/seicode_*.json")
        
        if not json_files: 
            print("❌ seicode_complete/ klasöründe JSON dosyası bulunamadı!")
            print("💡 Önce 'python bot/seicode_scraper.py' çalıştırın")
            exit(1)
        
        # En son oluşturulan dosyayı bul
        json_files.sort(key=os.path.getmtime, reverse=True)
        
        print(f"📋 Bulunan JSON dosyaları ({len(json_files)} adet):\n")
        
        for i, file in enumerate(json_files, 1):
            try:
                # Dosya içeriğini oku
                with open(file, 'r', encoding='utf-8') as f:
                    file_data = json.load(f)
                
                anime_title = file_data['anime']['title']
                episodes = len(file_data['episodes'])
                videos = sum(len(ep. get('video_sources', [])) for ep in file_data['episodes'])
                
                # Dosya oluşturulma tarihi
                mtime = os.path.getmtime(file)
                date_str = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M')
                
                print(f"{i}.{os.path.basename(file)}")
                print(f"   Anime: {anime_title}")
                print(f"   Bölüm: {episodes} | Video: {videos}")
                print(f"   Tarih: {date_str}")
                print()
            except Exception as e:
                print(f"{i}.{os.path.basename(file)} - ⚠️ Okunamadı: {e}\n")
        
        # Kullanıcıdan seçim al
        print(f"\n0.❌ İptal")
        print(f"A.🔄 TÜM dosyaları sırayla içe aktar\n")
        
        selection = input(f"Hangi dosyayı içe aktarmak istersiniz? (1-{len(json_files)}/A/0): ").strip()
        
        # Toplu içe aktarma
        if selection.upper() == 'A':
            batch_import_all()
            exit(0)
        
        try:
            sel_num = int(selection)
            if sel_num == 0:
                print("❌ İptal edildi")
                exit(0)
            elif 1 <= sel_num <= len(json_files):
                json_file = json_files[sel_num - 1]
            else:
                print("❌ Geçersiz seçim!")
                exit(1)
        except ValueError:
            print("❌ Geçersiz numara!")
            exit(1)
    
    # Dosya var mı kontrol et
    if not os.path.exists(json_file):
        print(f"❌ Dosya bulunamadı:  {json_file}")
        exit(1)
    
    # İçe aktar
    result = import_anime_data(json_file)
    
    if result['success']:
        print(f"\n🎉 Başarılı!  Anime ID: {result['anime_id']}")
        print(f"📺 {result['episodes_added']} bölüm eklendi")
        print(f"🎥 {result['sources_added']} video kaynağı eklendi")
    else:
        print(f"\n💔 Başarısız:  {result['error']}")