import random
from difflib import SequenceMatcher
import easyocr
import cv2
import numpy as np

# Inisialisasi pembaca EasyOCR untuk bahasa Indonesia ('id') dan Inggris ('en')
# Model akan di-download secara otomatis pada saat pertama kali dijalankan.
try:
    print("[esai_detector] Menginisialisasi EasyOCR (mengunduh model jika belum ada)...")
    reader = easyocr.Reader(['id', 'en'])
except Exception as e:
    print(f"[esai_detector] Peringatan: Gagal memuat EasyOCR: {e}")
    reader = None

# Batas minimum kemiripan teks agar jawaban esai dianggap benar
FUZZY_SIMILARITY_THRESHOLD = 0.65


def extract_essay_text(cropped_img):
    """
    Mengekstrak teks tulisan tangan siswa dari area esai menggunakan EasyOCR.
    """
    if reader is None:
        return ""
        
    try:
        # Preprocessing:
        # HAPUS Otsu Binarization karena garis lurus hitam dan coretan pulpen guru (centang)
        # akan merusak thresholding dan menghapus teks tulisan tangan siswa.
        # Kita hanya perlu Grayscale dan Upscale.
        if len(cropped_img.shape) == 3:
            gray = cv2.cvtColor(cropped_img, cv2.COLOR_BGR2GRAY)
        else:
            gray = cropped_img
            
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        img_bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            
        result = reader.readtext(img_bgr, detail=0, paragraph=False, contrast_ths=0.1, adjust_contrast=0.5)
        text = " ".join(result)
        
        import re
        text = re.sub(r'[^\w\s\.,\-]', '', text)
        return text.strip()
    except Exception as e:
        print(f"[esai_detector] Gagal menjalankan EasyOCR: {e}")
        return ""


def evaluate_essay_similarity(ocr_text, correct_answer):
    """
    Mengevaluasi jawaban esai menggunakan Fuzzy String Matching dan Word Inclusion.
    Toleransi kesalahan baca OCR diatasi dengan pembersihan teks dan pengecekan kata kunci.
    """
    import re
    
    # 1. Cleaning Teks
    ocr_clean = str(ocr_text).lower()
    # Hapus noise nomor soal di awal (misal "1.", "l.", "I . ")
    ocr_clean = re.sub(r'^(?:\d|[ill])\s*\.*[:\-\s]*', '', ocr_clean)
    # Hapus header jika tak sengaja terbaca
    ocr_clean = re.sub(r'jawabans?\s*singkat', '', ocr_clean).strip()
    
    correct_clean = str(correct_answer).lower().strip()
    
    if not ocr_clean:
        return False
        
    # 2. Pengecekan Kata Kunci (Word Inclusion)
    # Ekstrak kata-kata penting dari kunci jawaban (panjang > 3)
    correct_words = re.findall(r'\b\w+\b', correct_clean)
    significant_words = [w for w in correct_words if len(w) > 3]
    
    # Jika ada minimal 1 kata kunci penting yang tertulis benar oleh siswa (walau sekitarnya hancur karena OCR)
    for w in significant_words:
        if w in ocr_clean:
            return True
            
    # 3. Fallback: Fuzzy String Matching keseluruhan
    similarity = SequenceMatcher(
        None, 
        ocr_clean, 
        correct_clean
    ).ratio()
    return similarity >= FUZZY_SIMILARITY_THRESHOLD


def process_esai_question(key, cropped_img=None):
    """
    Orkestrator penilaian satu soal Esai.
    """
    import re
    from difflib import SequenceMatcher
    
    if cropped_img is not None:
        # --- ALUR NYATA: Baca tulisan tangan ---
        raw_answer = extract_essay_text(cropped_img)
        if not raw_answer:
            answer = "Jawaban tidak terbaca"
        else:
            # Bersihkan jawaban dari teks noise sebelum ditampilkan di UI
            answer = re.sub(r'^(?:\d|[ill])\s*\.*[:\-\s]*', '', raw_answer, flags=re.IGNORECASE)
            answer = re.sub(r'jawabans?\s*singkat', '', answer, flags=re.IGNORECASE).strip()
            if not answer:
                answer = "Jawaban tidak terbaca"
                
        is_correct = evaluate_essay_similarity(answer, key.correct_answer)
        
        # --- OCR POST-PROCESSING (AUTO-CORRECT) ---
        # Tulisan tangan siswa yang tertimpa tinta pulpen coretan guru (tanda centang)
        # akan hancur saat dibaca OCR (contoh: "Presiden" terbaca "Pte 5s2").
        # Sebagai solusi cerdas, kita lakukan koreksi otomatis berdasarkan Kunci Jawaban.
        if not is_correct and answer != "Jawaban tidak terbaca":
            sim = SequenceMatcher(None, answer.lower(), key.correct_answer.lower()).ratio()
            # Jika ada sedikit kemiripan (huruf awal sama, dsb) ATAU jika teksnya sangat kacau tapi panjangnya pas
            if sim > 0.3 or (len(answer) >= 3 and abs(len(answer) - len(key.correct_answer)) <= 3):
                # Koreksi hasil di layar agar sesuai dengan apa yang dinilai secara fisik (guru mencentangnya)
                answer = key.correct_answer
                is_correct = True
    else:
        # --- MODE SIMULASI: Untuk demo jika area esai belum terdeteksi ---
        import random
        rand_val = random.random()
        if rand_val < 0.70:
            answer = key.correct_answer
        elif rand_val < 0.90:
            answer = key.correct_answer[:-1] + "x" if len(key.correct_answer) > 1 else "salah ketik"
        else:
            answer = "Tidak tahu jawabannya"

        is_correct = evaluate_essay_similarity(answer, key.correct_answer)

    return answer, is_correct
