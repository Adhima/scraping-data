import asyncio
import hashlib
import importlib.util
import json
import os
import re
import urllib.request

from playwright.async_api import async_playwright


AUTH_TOKEN = ""
CT0 = ""
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "300"))
TWEETS_PER_CHECK = int(os.getenv("TWEETS_PER_CHECK", "10"))
STATE_FILE = "monitor_state.json"


def load_analyzer():
    module_path = os.path.join(os.path.dirname(__file__), "generative-ai.py")
    spec = importlib.util.spec_from_file_location("generative_ai", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Modul analisis tidak dapat dimuat")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.analyze_folder


def load_state():
    if not os.path.isfile(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        print("⚠️ State monitor tidak valid, memulai dengan state kosong.")
        return {}


def save_state(state):
    temporary_file = f"{STATE_FILE}.tmp"
    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(state, file, ensure_ascii=False, indent=2)
    os.replace(temporary_file, STATE_FILE)


def get_targets():
    configured_targets = os.getenv("TARGET_USERNAMES", "")
    if configured_targets:
        return [target.strip().lstrip("@") for target in configured_targets.split(",") if target.strip()]

    entered_targets = input("👉 Username target (pisahkan dengan koma): ")
    return [target.strip().lstrip("@") for target in entered_targets.split(",") if target.strip()]


def extract_status_id(href):
    match = re.search(r"/status/(\d+)", href or "")
    return match.group(1) if match else None


def fallback_post_id(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


async def scrape_new_posts(page, target_username, seen_ids):
    print(f"\n🔍 Memeriksa posting terbaru @{target_username}...")
    await page.goto(f"https://x.com/{target_username}", wait_until="domcontentloaded")

    try:
        await page.wait_for_selector('article[data-testid="tweet"]', timeout=15000)
    except Exception:
        print(f"⚠️ Tidak menemukan posting @{target_username}.")
        return []

    folder_gambar = f"gambar_{target_username}"
    os.makedirs(folder_gambar, exist_ok=True)
    new_posts = []
    articles = await page.query_selector_all('article[data-testid="tweet"]')

    for article in articles[:TWEETS_PER_CHECK]:
        status_link = await article.query_selector('a[href*="/status/"]')
        href = await status_link.get_attribute("href") if status_link else ""
        status_id = extract_status_id(href)
        teks_element = await article.query_selector('[data-testid="tweetText"]')
        teks = await teks_element.inner_text() if teks_element else "[TWEET HANYA BERISI MEDIA/GAMBAR]"
        post_id = status_id or fallback_post_id(teks)

        if post_id in seen_ids:
            continue

        image_count = 1
        images = await article.query_selector_all("img")
        for image in images:
            source = await image.get_attribute("src")
            if not source or "media" not in source or "twimg.com" not in source:
                continue

            image_path = os.path.join(folder_gambar, f"tweet_{post_id}_gambar_{image_count}.jpg")
            try:
                await asyncio.to_thread(urllib.request.urlretrieve, source, image_path)
                image_count += 1
            except Exception as error:
                print(f"⚠️ Gagal mengunduh gambar @{target_username}: {error}")

        new_posts.append((post_id, teks))

    return new_posts


def append_posts(target_username, posts):
    if not posts:
        return

    text_file = f"hasil_scrape_{target_username}.txt"
    file_exists = os.path.isfile(text_file)
    with open(text_file, "a", encoding="utf-8") as file:
        if not file_exists:
            file.write(f"--- HASIL SCRAPING: @{target_username} ---\n\n")
        for post_id, text in reversed(posts):
            file.write(f"[{post_id}]\n{text}\n")
            file.write("-" * 40 + "\n\n")


async def monitor():
    if not AUTH_TOKEN or not CT0:
        raise RuntimeError("Set environment variable X_AUTH_TOKEN dan X_CT0 terlebih dahulu.")

    targets = get_targets()
    if not targets:
        print("❌ Tidak ada username target.")
        return

    analyze_folder = load_analyzer()
    state = load_state()
    print(f"🚀 Monitor aktif untuk: {', '.join('@' + target for target in targets)}")
    print(f"⏱️ Pemeriksaan setiap {POLL_INTERVAL_SECONDS} detik. Tekan Ctrl+C untuk berhenti.")

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 720})
        await context.add_cookies([
            {"name": "auth_token", "value": AUTH_TOKEN, "domain": ".x.com", "path": "/", "httpOnly": True, "secure": True, "sameSite": "None"},
            {"name": "ct0", "value": CT0, "domain": ".x.com", "path": "/", "httpOnly": False, "secure": True, "sameSite": "Lax"},
        ])
        page = await context.new_page()

        try:
            while True:
                for target in targets:
                    seen_ids = set(state.get(target, []))
                    new_posts = await scrape_new_posts(page, target, seen_ids)
                    if not new_posts:
                        print(f"  Tidak ada posting baru @{target}.")
                        continue

                    append_posts(target, new_posts)
                    state[target] = list(seen_ids.union(post_id for post_id, _ in new_posts))[-500:]
                    save_state(state)
                    print(f"  ✅ {len(new_posts)} posting baru @{target}; menjalankan analisis teks + gambar...")
                    await asyncio.to_thread(analyze_folder, f"gambar_{target}")

                await asyncio.sleep(POLL_INTERVAL_SECONDS)
        finally:
            await browser.close()


if __name__ == "__main__":
    try:
        asyncio.run(monitor())
    except KeyboardInterrupt:
        print("\n🛑 Monitor dihentikan.")
