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
FUZZY_SIMILARITY_THRESHOLD = 0.60


def extract_essay_text(cropped_img):
    """
    Mengekstrak teks tulisan tangan siswa dari area esai menggunakan EasyOCR.

    Args:
        cropped_img (np.ndarray): Gambar area esai yang sudah di-crop.

    Returns:
        str: Teks hasil bacaan OCR.
    """
    if reader is None:
        return ""
        
    try:
        # EasyOCR bekerja paling baik dengan gambar BGR yang jelas
        if len(cropped_img.shape) == 2:
            # Jika grayscale, konversi ke BGR
            img_bgr = cv2.cvtColor(cropped_img, cv2.COLOR_GRAY2BGR)
        else:
            img_bgr = cropped_img
            
        # Mengekstrak teks (detail=0 mengembalikan hanya string)
        result = reader.readtext(img_bgr, detail=0)
        
        # Menggabungkan hasil (list of strings) menjadi satu teks
        text = " ".join(result)
        return text.strip()
    except Exception as e:
        print(f"[esai_detector] Gagal menjalankan EasyOCR: {e}")
        return ""


def evaluate_essay_similarity(ocr_text, correct_answer):
    """
    Mengevaluasi jawaban esai menggunakan Fuzzy String Matching.

    Toleransi kesalahan baca OCR diatasi dengan cara mengecek persentase
    kemiripan karakter antara hasil bacaan OCR dengan kunci jawaban.

    Args:
        ocr_text (str): Teks yang dibaca oleh Tesseract OCR.
        correct_answer (str): Kunci jawaban esai dari database.

    Returns:
        bool: True jika kemiripan >= FUZZY_SIMILARITY_THRESHOLD.
    """
    similarity = SequenceMatcher(
        None, 
        str(ocr_text).lower(), 
        str(correct_answer).lower()
    ).ratio()
    return similarity >= FUZZY_SIMILARITY_THRESHOLD


def process_esai_question(key, cropped_img=None):
    """
    Orkestrator penilaian satu soal Esai.

    Jika `cropped_img` tersedia, proses nyata (OCR) akan dijalankan.
    Jika tidak ada crop (mode demo/simulasi), gunakan Simulasi Cerdas.

    Args:
        key: Objek kunci jawaban dengan atribut `question_number` dan `correct_answer`.
        cropped_img (np.ndarray | None): Crop area esai dari gambar LJK.

    Returns:
        tuple[str, bool]: (jawaban_siswa, is_correct)
    """
    if cropped_img is not None:
        # --- ALUR NYATA: Baca tulisan tangan dengan Tesseract ---
        answer = extract_essay_text(cropped_img)
        if not answer:
            answer = "Jawaban tidak terbaca"
        is_correct = evaluate_essay_similarity(answer, key.correct_answer)
    else:
        # --- MODE SIMULASI: Untuk demo jika area esai belum terdeteksi ---
        rand_val = random.random()
        if rand_val < 0.70:
            answer = key.correct_answer
        elif rand_val < 0.90:
            answer = key.correct_answer[:-1] + "x" if len(key.correct_answer) > 1 else "salah ketik"
        else:
            answer = "Tidak tahu jawabannya"

        is_correct = evaluate_essay_similarity(answer, key.correct_answer)

    return answer, is_correct
