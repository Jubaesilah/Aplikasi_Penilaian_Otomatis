# Sistem Penilaian Lembar Jawaban (LJK) Otomatis Berbasis Web
Sistem ini menggunakan kecerdasan buatan (CNN) dan *Optical Character Recognition* (Tesseract-OCR) untuk mengevaluasi secara otomatis lembar jawaban siswa yang berupa pilihan ganda (silang) maupun tulisan tangan (esai).

## 🛠️ Persyaratan Sistem (*Prerequisites*)
Sebelum menjalankan program ini, pastikan komputer Anda (Windows) sudah memiliki:
1. **Python 3.7+** terinstal di sistem Anda.
2. **Tesseract-OCR** terinstal di direktori default (`C:\Program Files\Tesseract-OCR\tesseract.exe`).
   - *Link Download Tesseract*: [UB-Mannheim Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) (Silakan unduh versi *64-bit*).

---

## 🚀 Cara Instalasi & Menjalankan Aplikasi

Ikuti langkah-langkah di bawah ini secara berurutan melalui terminal Anda (Command Prompt atau PowerShell):

### Langkah 1: Aktifkan Virtual Environment
Buka terminal di dalam folder proyek ini (misal di `d:\Project_skripsi_Penilaian_Otomatis`), lalu aktifkan lingkungan virtual (`venv`):

- **Command Prompt (CMD):**
  ```cmd
  venv\Scripts\activate.bat
  ```
- **PowerShell:**
  ```powershell
  .\venv\Scripts\activate
  ```
- **Git Bash:**
  ```bash
  source venv/Scripts/activate
  ```
*(Tanda bahwa Anda berhasil masuk adalah munculnya tulisan `(venv)` di awal teks terminal Anda).*

### Langkah 2: Instal Library Python
Jika Anda baru pertama kali mengatur ini, instal semua pustaka (*library*) yang dibutuhkan dengan perintah:
```bash
pip install -r requirements.txt
```

### Langkah 3: Melatih Model AI (Opsional)
Jika Anda mengganti *dataset* gambar LJK atau belum melatih modelnya sama sekali, Anda wajib menjalankan *training* agar kecerdasan buatan dapat mempelajari polanya:
```bash
python train.py
```
*Tunggu hingga proses selesai dan menghasilkan file `model.keras`.*

### Langkah 4: Jalankan Server Web (Flask)
Untuk menghidupkan *website* penilaian, ketikkan perintah berikut di dalam terminal yang sama (yang masih berada di dalam mode `venv`):
```bash
python run.py
```

### Langkah 5: Buka Aplikasi
Setelah muncul log bertuliskan `Running on http://127.0.0.1:5000`, buka *browser* kesayangan Anda (Chrome, Edge, Firefox) lalu kunjungi alamat tersebut:
👉 **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## ⚠️ Mengatasi Error yang Sering Muncul
1. **`ModuleNotFoundError: No module named 'flask_sqlalchemy'` (atau library lain)**
   - *Penyebab*: Anda menjalankan `python run.py` secara langsung tanpa mengaktifkan `venv` (Langkah 1) terlebih dahulu.
   - *Solusi*: Selalu pastikan terminal memunculkan teks `(venv)` sebelum mengeksekusi script.

2. **`pytesseract.pytesseract.TesseractNotFoundError`**
   - *Penyebab*: Aplikasi Tesseract-OCR belum diunduh dan diinstal ke dalam komputer Windows Anda.
   - *Solusi*: Instal Tesseract (lihat bagian Prasyarat) tanpa merubah lokasi instalasinya.

3. **Gagal Mendeteksi "Jawaban" saat Penilaian**
   - *Solusi*: Pastikan model Anda (`model.keras`) adalah hasil pelatihan (*training*) dari data gambar (*dataset*) yang Anda kumpulkan sendiri menggunakan fitur pengenalan Roboflow, lalu jalankan `python train.py`.
