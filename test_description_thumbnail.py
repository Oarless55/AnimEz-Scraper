# test_description_thumbnail.py
import requests
import json

anime_slug = "the-fragrant-flower-blooms-with-dignity"

response = requests.get(f"https://next-api.seicode.net/anime/{anime_slug}")
data = response.json()

print("="*60)
print("📋 ANIME SEVİYESİ")
print("="*60)

# Description kontrol
desc_fields = ['summary', 'description', 'overview', 'synopsis']
for field in desc_fields:
    value = data.get(field)
    if value:
        print(f"✅ {field}: {value[:100]}...")
    else:
        print(f"❌ {field}: YOK")

print("\n" + "="*60)
print("🖼️ GÖRSELLER")
print("="*60)

# Pictures objesi
pictures = data.get('pictures', {})
print(f"Pictures objesi: {pictures}")

# Avatar/Poster
poster_fields = ['avatar', 'poster', 'image', 'thumbnail', 'cover']
for field in poster_fields:
    value = pictures.get(field) or data.get(field)
    if value:
        print(f"✅ {field}: {value[:80]}...")
    else:
        print(f"❌ {field}: YOK")

# Banner/Background
banner_fields = ['banner', 'backdrop', 'background', 'cover']
for field in banner_fields:
    value = pictures.get(field) or data.get(field)
    if value:
        print(f"✅ {field}: {value[:80]}...")
    else:
        print(f"❌ {field}: YOK")

print("\n" + "="*60)
print("📺 BÖLÜM SEVİYESİ")
print("="*60)

# İlk sezon ve bölümü kontrol et
seasons = data.get('seasons', [])
if seasons:
    first_season = seasons[0]
    episodes = first_season.get('episodes', [])
    
    if episodes:
        first_ep = episodes[0]
        print(f"\nİlk Bölüm (Episode {first_ep. get('episode_number')}):")
        print(f"  title: {first_ep.get('title', 'YOK')}")
        print(f"  description: {first_ep.get('description', 'YOK')}")
        print(f"  thumbnail: {first_ep.get('thumbnail', 'YOK')}")
        print(f"  thumbnail_url: {first_ep. get('thumbnail_url', 'YOK')}")
        print(f"  image: {first_ep.get('image', 'YOK')}")
        print(f"  still_path: {first_ep. get('still_path', 'YOK')}")
        
        print(f"\n  Tüm alanlar: {list(first_ep.keys())}")
    else:
        print("❌ Bölüm yok")
else:
    print("❌ Sezon yok")

# Tam veriyi kaydet
with open('debug_full_response.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, indent=2, ensure_ascii=False)

print("\n✅ Tam API yanıtı kaydedildi: debug_full_response.json")