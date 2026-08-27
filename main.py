import asyncio
import os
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
                        await page.wait_for_selector('[data-testid="tweetText"]', timeout=10000)
                    except:
                        print(f"⚠️ [SKIP] Tidak menemukan tweet di @{target_username} (Mungkin digembok/tidak ada post).")
                        continue # Lanjut ke target berikutnya di dalam list
                    
                    tweets_data = []
                    
                    while len(tweets_data) < jumlah_tweet:
                        tweets = await page.query_selector_all('[data-testid="tweetText"]')
                        
                        for tweet in tweets:
                            teks = await tweet.inner_text()
                            if teks not in tweets_data and len(tweets_data) < jumlah_tweet:
                                tweets_data.append(teks)
                                print(f"  ✔️ Tweet ke-{len(tweets_data)} diambil")
                        
                        await page.evaluate("window.scrollBy(0, 1500);")
                        await page.wait_for_timeout(2500)
                        
                    # SIMPAN FILE PER AKUN
                    nama_file = f"hasil_scrape_{target_username}.txt"
                    with open(nama_file, "w", encoding="utf-8") as f:
                        f.write(f"--- HASIL SCRAPING: @{target_username} ---\n\n")
                        for i, t in enumerate(tweets_data, 1):
                            f.write(f"[{i}]\n{t}\n")
                            f.write("-" * 40 + "\n\n")
                    
                    print(f"🎉 [SELESAI] Data @{target_username} disimpan di: {nama_file}")

        except Exception as e:
            print(f"\n❌ Terjadi kesalahan fatal: {e}")
        
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())