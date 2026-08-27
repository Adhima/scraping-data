import asyncio
from playwright.async_api import async_playwright

# Masukkan value cookies dari F12 browser biasa Anda di sini
AUTH_TOKEN = "4bf945e753b45d42f6c3f9683edaf22b6c25edbb"
CT0 = "4b5a85920c8bc8cbb6ec09f3b218807da8ccb443290c0f55084625630c5a71189c84c6890d2024ab3c892438d2508497fd1f79a70a47994f241d50ac318ee16dadac8865b7e0e8525512106d36fc3220"

async def main():
    async with async_playwright() as p:
        print("🚀 Menjalankan Browser Playwright via Cookies...")
        
        # Buka Chromium browser
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(viewport={'width': 1280, 'height': 720})

        # Inject cookies langsung ke sesi browser
        await context.add_cookies([
            {
                'name': 'auth_token',
                'value': AUTH_TOKEN,
                'domain': '.x.com',
                'path': '/',
                'httpOnly': True,
                'secure': True,
                'sameSite': 'None'
            },
            {
                'name': 'ct0',
                'value': CT0,
                'domain': '.x.com',
                'path': '/',
                'httpOnly': False,
                'secure': True,
                'sameSite': 'Lax'
            }
        ])

        page = await context.new_page()

        try:
            # Langsung buka beranda X tanpa login
            print("Membuka X...")
            await page.goto("https://x.com/home")
            await page.wait_for_timeout(3000) # Tunggu 3 detik untuk memastikan sesi aktif
            
            # INPUT DAN SCRAPING
            target_username = input("\n👉 Masukkan username target (tanpa @): ")
            jumlah_tweet = int(input("👉 Berapa tweet yang mau diambil?: "))

            print(f"\n🔍 Menuju profil @{target_username}...")
            await page.goto(f"https://x.com/{target_username}")
            
            # Tunggu elemen tweet muncul
            await page.wait_for_selector('[data-testid="tweetText"]', timeout=15000)
            
            tweets_data = []
            
            while len(tweets_data) < jumlah_tweet:
                tweets = await page.query_selector_all('[data-testid="tweetText"]')
                
                for tweet in tweets:
                    teks = await tweet.inner_text()
                    if teks not in tweets_data and len(tweets_data) < jumlah_tweet:
                        tweets_data.append(teks)
                        print(f"✔️ Berhasil mengambil tweet ke-{len(tweets_data)}")
                
                # Scroll ke bawah untuk memuat tweet lama
                await page.evaluate("window.scrollBy(0, 1500);")
                await page.wait_for_timeout(2500)
                
            # SIMPAN KE TXT
            nama_file = f"hasil_scrape_{target_username}.txt"
            with open(nama_file, "w", encoding="utf-8") as f:
                f.write(f"--- HASIL SCRAPING: @{target_username} ---\n\n")
                for i, t in enumerate(tweets_data, 1):
                    f.write(f"[{i}]\n{t}\n")
                    f.write("-" * 40 + "\n\n")
            
            print(f"\n🎉 Selesai! Data berhasil disimpan di file: {nama_file}")

        except Exception as e:
            print(f"\n❌ Terjadi kesalahan: {e}")
        
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())