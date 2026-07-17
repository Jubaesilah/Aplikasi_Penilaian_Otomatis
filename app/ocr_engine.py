"""
ocr_engine.py — Orkestrator Penilaian Otomatis

File ini merupakan titik masuk tunggal (single entry point) untuk sistem penilaian.
Bertugas mengoordinasikan modul-modul dari package `ml`:
  - ml.preprocessor   → Persiapan gambar
  - ml.pg_detector    → Penilaian Pilihan Ganda (OpenCV)
  - ml.esai_detector  → Penilaian Esai (CNN + Tesseract)
  - ml.cnn_classifier → Validasi area jawaban menggunakan CNN
"""

import sys
import os

# Tambahkan root project ke sys.path agar package `ml` bisa diimpor dari folder `app`
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ml.preprocessor import preprocess_image
from ml.pg_detector import apply_perspective_transform, detect_bubble_rows, score_pg_row
from ml.esai_detector import process_esai_question
from ml.cnn_classifier import CNNClassifier


class OCREngine:
    """
    Orkestrator utama sistem penilaian otomatis berbasis LJK (Lembar Jawaban Komputer).

    Memisahkan tanggung jawab:
    - Pilihan Ganda : murni OpenCV (OMR / Pixel Scoring)
    - Esai          : Tesseract OCR + Fuzzy String Matching
    - CNN           : memvalidasi area jawaban pada citra (opsional, untuk skripsi)
    """

    def __init__(self, model_path='model.keras'):
        """
        Args:
            model_path (str): Path ke file model Keras (.keras).
        """
        self.cnn = CNNClassifier(model_path=model_path)

    def process_ljk(self, image_paths, exam_keys):
        """
        Orkestrator utama pemrosesan Lembar Jawaban Batch.
        Returns: (final_results, scored_img)
        """
        from ml.pg_detector import process_batch_pg
        
        # Proses Pilihan Ganda secara batch
        pg_results, scored_img = process_batch_pg(image_paths, exam_keys)
        
        # Iterasi ulang untuk menambahkan Esai yang disimulasikan
        final_results = []
        esai_idx = 1
        for key in exam_keys:
            if key.question_type == 'Pilihan Ganda':
                ans_obj = next((r for r in pg_results if str(r['question_number']) == str(key.question_number)), None)
                if ans_obj:
                    final_results.append(ans_obj)
                else:
                    final_results.append({
                        'question_number': key.question_number,
                        'ocr_answer': '-',
                        'is_correct': False
                    })
            else:  # Esai
                cropped_img = None
                from ml.pg_detector import ESAI_ROI_MAP
                try:
                    # Gunakan esai_idx (1-5) daripada question_number (11-15) agar selalu cocok dengan kotak
                    box_idx = esai_idx
                    esai_idx += 1
                    
                    if scored_img is not None and box_idx in ESAI_ROI_MAP:
                        x1, y1, x2, y2 = ESAI_ROI_MAP[box_idx]
                        h, w = scored_img.shape[:2]
                        x1, y1 = max(0, x1), max(0, y1)
                        x2, y2 = min(w, x2), min(h, y2)
                        if y2 > y1 and x2 > x1:
                            # Use a clean copy so rectangles drawn later don't interfere
                            cropped_img = scored_img[y1:y2, x1:x2].copy()
                            
                            # --- INTEGRASI CNN (VALIDASI ROI) ---
                            if self.cnn and self.cnn.is_ready:
                                import cv2
                                gray_crop = cv2.cvtColor(cropped_img, cv2.COLOR_BGR2GRAY) if len(cropped_img.shape) == 3 else cropped_img
                                _, thresh_crop = cv2.threshold(gray_crop, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
                                
                                # CNN memvalidasi apakah potongan gambar ini benar-benar area Esai (bukan terbalik/salah deteksi)
                                cnn_prediction = self.cnn.predict(thresh_crop)
                                print(f"[OCR+CNN] Validasi Area Soal {key.question_number}: {cnn_prediction}")
                                
                                # Jika model sangat yakin ini bukan esai (misal salah kertas), kita bisa memberi warning.
                                # Untuk saat ini, kita log pembuktian bahwa CNN bekerja beriringan dengan OCR.
                                
                except Exception as e:
                    print(f"Error cropping esai: {e}")
                    
                answer, is_correct = process_esai_question(key, cropped_img=cropped_img)
                final_results.append({
                    'question_number': key.question_number,
                    'ocr_answer': answer,
                    'is_correct': is_correct
                })

        return final_results, scored_img


# Instansiasi global — dipakai langsung oleh routes.py
ocr_engine = OCREngine()
