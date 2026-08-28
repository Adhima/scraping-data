import asyncio
import os
import urllib.request
#from dotenv import load_dotenv
from playwright.async_api import async_playwright

#load_dotenv()
AUTH_TOKEN = "4090992e3850c971257e34b1e05dd71ebc58b1ec"
CT0 = "aa4327a68d123d474fa0c9117c346587c5c098cba740a4fba4b9a8571b0542cfeea957b0c37c8a19dac039e105687d9341ee05090cc57c326e416868cb47546efbc12c339d76d78018ad6cd46dd033fd"

async def main():
    async with async_playwright() as p:
        print("🚀 Menjalankan Browser Playwright via Cookies...")
        
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={'width': 1280, 'height': 720})

        await context.add_cookies([
            {'name': 'auth_token', 'value': AUTH_TOKEN, 'domain': '.x.com', 'path': '/', 'httpOnly': True, 'secure': True, 'sameSite': 'None'},
            {'name': 'ct0', 'value': CT0, 'domain': '.x.com', 'path': '/', 'httpOnly': False, 'secure': True, 'sameSite': 'Lax'}
        ])

        page = await context.new_page()

        try:
            print("Membuka X...")
            await page.goto("https://x.com/home")
            await page.wait_for_timeout(3000) 
            
            while True:
                print("\n" + "="*60)
                # INPUT MULTI AKUN DIPISAH KOMA
                input_targets = input("👉 Masukkan username target (pisahkan dengan koma, contoh: elonmusk, jokowi) atau ketik 'exit': ")
                
                if input_targets.lower() == 'exit':
                    print("🚪 Menutup program...")
                    break 
                
                # Mengubah input menjadi list (daftar) dan membersihkan spasi berlebih
                target_list = [uname.strip() for uname in input_targets.split(',')]
                
                input_jumlah = input("👉 Berapa tweet yang mau diambil per akun?: ")
                if not input_jumlah.isdigit():
                    print("❌ Harap masukkan angka yang valid!")
                    continue 
                    
                jumlah_tweet = int(input_jumlah)
                print("="*60)

                # LOOPING UNTUK SETIAP AKUN DI DALAM LIST
                for target_username in target_list:
                    if not target_username: # Lewati jika ada yang kosong (misal karena koma ganda)
                        continue
                        
                    print(f"\n🔍 [PROSES] Menuju profil @{target_username}...")
                    await page.goto(f"https://x.com/{target_username}")
                    
                    try:
                        # Kita tunggu artikel/tweet utuhnya muncul
                        await page.wait_for_selector('article[data-testid="tweet"]', timeout=10000)
                    except:
                        print(f"⚠️ [SKIP] Tidak menemukan tweet di @{target_username} (Mungkin digembok/tidak ada post).")
                        continue 
                    
                    # --- BUAT FOLDER KHUSUS GAMBAR AKUN INI ---
                    folder_gambar = f"gambar_{target_username}"
                    os.makedirs(folder_gambar, exist_ok=True)
                        
                    tweets_data = [] # Untuk menyimpan teks
                    processed_ids = set() # Untuk melacak tweet yang sudah diproses agar tidak dobel
                    
                    while len(tweets_data) < jumlah_tweet:
                        # Kita ambil "Wadah" tiap tweet
                        articles = await page.query_selector_all('article[data-testid="tweet"]')
                        
                        for tweet in articles:
                            if len(tweets_data) >= jumlah_tweet:
                                break # Stop jika jumlah target sudah tercapai
                            
                            # 1. AMBIL TEKS
                            teks_el = await tweet.query_selector('[data-testid="tweetText"]')
                            teks = await teks_el.inner_text() if teks_el else "[TWEET HANYA BERISI MEDIA/GAMBAR]"
                            
                            # Cek Duplikasi: Jika teks ini sudah pernah diproses, skip ke tweet selanjutnya
                            if teks in processed_ids and teks != "[TWEET HANYA BERISI MEDIA/GAMBAR]":
                                continue
                                
                            processed_ids.add(teks)
                            tweets_data.append(teks)
                            current_idx = len(tweets_data)
                            
                            print(f"  ✔️ Tweet ke-{current_idx} diproses")
                            
                            # 2. AMBIL GAMBAR
                            images = await tweet.query_selector_all('img')
                            img_count = 1
                            for img in images:
                                src = await img.get_attribute("src")
                                
                                # Filter: Hanya ambil gambar yang berbau "media" (bukan foto profil)
                                if src and "media" in src and "twimg.com" in src:
                                    # Nama file: contoh: tweet_1_gambar_1.jpg
                                    nama_file_img = os.path.join(folder_gambar, f"tweet_{current_idx}_gambar_{img_count}.jpg")
                                    
                                    try:
                                        # Gunakan asyncio.to_thread agar download tidak membuat proses async macet
                                        await asyncio.to_thread(urllib.request.urlretrieve, src, nama_file_img)
                                        print(f"      📸 Unduh gambar: {nama_file_img}")
                                        img_count += 1
                                    except Exception as e:
                                        print(f"      ❌ Gagal unduh gambar: {e}")
                        
                        # Scroll ke bawah untuk meload tweet selanjutnya
                        await page.evaluate("window.scrollBy(0, 1500);")
                        await page.wait_for_timeout(2500)
                        
                    # SIMPAN FILE PER AKUN
                    nama_file_teks = f"hasil_scrape_{target_username}.txt"
                    with open(nama_file_teks, "w", encoding="utf-8") as f:
                        f.write(f"--- HASIL SCRAPING: @{target_username} ---\n\n")
                        for i, t in enumerate(tweets_data, 1):
                            f.write(f"[{i}]\n{t}\n")
                            f.write("-" * 40 + "\n\n")
                    
                    print(f"🎉 [SELESAI] Data teks @{target_username} disimpan di: {nama_file_teks}")
                    print(f"📁 [SELESAI] Semua gambar disimpan di folder: {folder_gambar}/")

        except Exception as e:
            print(f"\n❌ Terjadi kesalahan fatal: {e}")
        
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())