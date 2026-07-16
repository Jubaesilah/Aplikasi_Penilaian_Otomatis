"""
Package `ml` — Modul Machine Learning untuk Sistem Penilaian Otomatis.

Struktur:
    preprocessor.py    → Pra-pemrosesan gambar (resize, grayscale, thresholding)
    cnn_classifier.py  → Memuat dan menjalankan inferensi Model CNN (Keras)
    pg_detector.py     → Deteksi bulatan LJK & penilaian Pilihan Ganda (OpenCV/OMR)
    esai_detector.py   → Ekstraksi teks esai (Tesseract OCR) & penilaian (Fuzzy Matching)
"""

from .preprocessor import preprocess_image
from .cnn_classifier import CNNClassifier
from .pg_detector import detect_bubble_rows, score_pg_row
from .esai_detector import process_esai_question, extract_essay_text

__all__ = [
    'preprocess_image',
    'CNNClassifier',
    'detect_bubble_rows',
    'score_pg_row',
    'process_esai_question',
    'extract_essay_text',
]
