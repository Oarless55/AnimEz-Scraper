# test_api.py
import requests
import json

def test_api():
    # 1. Ana liste API'si
    print("=" * 50)
    print("📡 Ana API Test Ediliyor...")
    print("=" * 50)
    
    response = requests.get("https://next-api.seicode.net/anime")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ API çalışıyor!")
        print(f"📊 Veri yapısı: {type(data)}")
        
        # İlk birkaç öğeyi göster
        if isinstance(data, list):
            print(f"📋 Toplam anime: {len(data)}")
            print(f"\nİlk anime örneği:")
            print(json.dumps(data[0], indent=2, ensure_ascii=False))
        elif isinstance(data, dict):
            print(f"📋 Anahtar listesi: {list(data.keys())}")
            print(f"\nİlk veri:")
            print(json.dumps(data, indent=2, ensure_ascii=False)[:500])
    else:
        print(f"❌ API hatası: {response.status_code}")
    
    # 2. Detay API'si
    print("\n" + "=" * 50)
    print("📡 Detay API Test Ediliyor...")
    print("=" * 50)
    
    response2 = requests.get("https://next-api.seicode.net/anime/the-fragrant-flower-blooms-with-dignity")
    
    if response2.status_code == 200:
        data2 = response2.json()
        print(f"✅ Detay API çalışıyor!")
        print(f"\nVeri yapısı:")
        print(json.dumps(data2, indent=2, ensure_ascii=False)[:1000])
    else:
        print(f"❌ Detay API hatası: {response2.status_code}")

if __name__ == "__main__":
    test_api()