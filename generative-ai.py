import os
import google.generativeai as genai
import PIL.Image

# Set GEMINI_API_KEY in the environment before starting the monitor.
GEMINI_API_KEY = ""  # Replace with your actual Gemini API key

# Konfigurasi AI (PENTING: Gunakan 'rest' agar tidak timeout seperti masalah sebelumnya)
genai.configure(api_key=GEMINI_API_KEY, transport="rest") 

# Kita gunakan Gemini 3.5 Flash karena sanggup melihat banyak gambar sekaligus
model = genai.GenerativeModel('gemini-3.5-flash')

def analyze_folder(folder_terpilih):
    if not GEMINI_API_KEY:
        raise RuntimeError("Set environment variable GEMINI_API_KEY terlebih dahulu.")

    print(f"\n👁️ Memulai analisis otomatis untuk {folder_terpilih}...")
    print(f"\nMembaca semua gambar di dalam folder {folder_terpilih}...")

    # File teks dibuat oleh main.py dengan nama yang mengikuti folder gambar.
    nama_file_teks = folder_terpilih.replace("gambar_", "hasil_scrape_", 1) + ".txt"
    if os.path.isfile(nama_file_teks):
        with open(nama_file_teks, "r", encoding="utf-8") as f:
            teks_scraping = f.read().strip()
        print(f"📝 Membaca hasil scraping dari {nama_file_teks}...")
    else:
        teks_scraping = "[HASIL SCRAPING TEKS TIDAK DITEMUKAN]"
        print(f"⚠️ File teks tidak ditemukan: {nama_file_teks}")
    
    # 4. Mengumpulkan semua file gambar (.jpg/.png) di dalam folder yang dipilih
    file_gambar = [f for f in os.listdir(folder_terpilih) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    
    if not file_gambar:
        print("❌ Tidak ada gambar di folder ini.")
        return
        
    print(f"📸 Menemukan {len(file_gambar)} gambar. Memproses untuk AI...")
    
    # 5. Memuat gambar ke memori menggunakan library Pillow
    kumpulan_gambar = []
    
    # Batasi maksimal 15 gambar agar API tidak kepenuhan (bisa disesuaikan)
    for file in file_gambar[:15]:
        path_gambar = os.path.join(folder_terpilih, file)
        img = PIL.Image.open(path_gambar)
        kumpulan_gambar.append(img)

    # 6. Membuat prompt dengan teks sebagai konteks utama sebelum gambar.
    prompt = f"""
    Anda adalah seorang analis media sosial profesional. Analisis data dari akun Twitter/X berikut.

    === HASIL SCRAPING TEKS (ANALISIS TERLEBIH DAHULU) ===
    {teks_scraping}

    === GAMBAR-GAMBAR POSTING ===
    Gambar dikirim setelah instruksi ini dan merupakan pelengkap dari hasil scraping teks.

    Berikan hasil dengan format berikut:
    **1. Analisis Teks:** Ringkas topik, tema, sentimen, klaim, prediksi, dan pesan utama dari teks.
    **2. Analisis Gambar:** Jelaskan isi visual, teks yang terlihat, konteks, dan pesan utama setiap gambar.
    **3. Analisis Gabungan:** Jelaskan kesesuaian atau perbedaan antara teks dan gambar serta insight pentingnya.
    **4. Kesimpulan:** Buat kesimpulan singkat dan menyeluruh berdasarkan analisis teks dan gambar.
    """

    print("\n🤖 Mengirim data visual ke Gemini AI untuk dianalisis (mohon tunggu sebentar)...\n")
    print("="*60)
    
    try:
        # 7. Memanggil AI: Kita kirimkan teks prompt DIGABUNG dengan list kumpulan gambar
        request_data = [prompt] + kumpulan_gambar
        response = model.generate_content(request_data)
        
        # Menampilkan hasil
        print(response.text)
        print("="*60)
        
        # 8. Menyimpan hasil analisis gabungan ke file baru
        nama_file_hasil = f"analisis_{folder_terpilih}.txt"
        with open(nama_file_hasil, "w", encoding="utf-8") as f:
            f.write(response.text)
            
        print(f"\n🎉 Selesai! Hasil analisis gambar telah disimpan ke dalam file: {nama_file_hasil}")
        
    except Exception as e:
        print(f"\n❌ Terjadi Error saat menghubungi AI: {e}")

def main():
    folders = [f for f in os.listdir('.') if os.path.isdir(f) and f.startswith('gambar_')]

    if not folders:
        print("❌ Tidak ditemukan folder gambar. Jalankan main.py dulu.")
        return

    print("📂 Folder target yang tersedia:")
    for i, folder in enumerate(folders, 1):
        print(f"  {i}. {folder}")

    pilihan = input("\n👉 Masukkan nomor target yang ingin dianalisis gambarnya: ")

    try:
        folder_terpilih = folders[int(pilihan) - 1]
    except (ValueError, IndexError):
        print("❌ Pilihan tidak valid!")
        return

    analyze_folder(folder_terpilih)

if __name__ == "__main__":
    main()