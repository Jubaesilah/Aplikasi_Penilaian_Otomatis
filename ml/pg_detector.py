"""
pg_detector.py — Deteksi Jawaban Pilihan Ganda dari Kertas Soal

Metode: OpenCV murni (tanpa CNN/OCR)
Format kertas: Siswa memberi tanda silang (X) di samping pilihan A/B/C/D/E
Prinsip: Area pilihan dengan jumlah piksel tinta (hitam) terbanyak = jawaban siswa

Alur:
  1. Pra-pemrosesan (Resize → Grayscale → GaussianBlur → AdaptiveThreshold)
  2. Perspective Transform (luruskan kertas yang miring/berputar)
  3. Untuk setiap soal: ambil crop area A, B, C, D, E
  4. Hitung piksel hitam (cv2.countNonZero) pada masing-masing area
  5. Indeks dengan piksel terbanyak → A/B/C/D/E
"""

import cv2
import numpy as np


# ===========================================================================
# KONFIGURASI GRID KERTAS SOAL
# Koordinat ini dihitung dari gambar yang sudah dinormalisasi ke ukuran 1024x1448
# (rasio A4). Sesuaikan nilai-nilai ini jika layout kertas berbeda.
# ===========================================================================

# Lebar dan tinggi target setelah perspective transform
# Gunakan 2048px agar tanda X tetap cukup piksel setelah resize dari foto 4K
PAPER_W = 2048
PAPER_H = 2896

# Opsi jawaban
VALID_OPTIONS = ['A', 'B', 'C', 'D']

# Koordinat ROI (Region of Interest) untuk setiap opsi per soal.
# Format: { nomor_soal: { 'A': (x1,y1,x2,y2), 'B': ..., ... } }
# Nilai ini HARUS dikalibrasi sesuai kertas soal Anda.
# Gunakan fungsi `calibrate_and_show()` di bawah untuk membantu kalibrasi.
#
# Untuk kertas soal SLB Dharma Wanita Kota Bogor (format ASAJ), perkiraan awal:
QUESTION_ROI_MAP = {
    # Kolom Kiri (Soal 1 - 5)
    1: {'A': (205, 1300, 265, 1360), 'B': (285, 1300, 345, 1360), 'C': (360, 1300, 420, 1360), 'D': (435, 1300, 495, 1360)},
    2: {'A': (205, 1390, 265, 1450), 'B': (285, 1390, 345, 1450), 'C': (360, 1390, 420, 1450), 'D': (435, 1390, 495, 1450)},
    3: {'A': (205, 1475, 265, 1535), 'B': (285, 1475, 345, 1535), 'C': (360, 1475, 420, 1535), 'D': (435, 1475, 495, 1535)},
    4: {'A': (205, 1560, 265, 1620), 'B': (285, 1560, 345, 1620), 'C': (360, 1560, 420, 1620), 'D': (435, 1560, 495, 1620)},
    5: {'A': (205, 1645, 265, 1705), 'B': (285, 1645, 345, 1705), 'C': (360, 1645, 420, 1705), 'D': (435, 1645, 495, 1705)},

    # Kolom Kanan (Soal 6 - 10)
    6: {'A': (895, 1300, 955, 1360), 'B': (972, 1300, 1032, 1360), 'C': (1047, 1300, 1107, 1360), 'D': (1118, 1300, 1178, 1360)},
    7: {'A': (895, 1390, 955, 1450), 'B': (972, 1390, 1032, 1450), 'C': (1047, 1390, 1107, 1450), 'D': (1118, 1390, 1178, 1450)},
    8: {'A': (895, 1475, 955, 1535), 'B': (972, 1475, 1032, 1535), 'C': (1047, 1475, 1107, 1535), 'D': (1118, 1475, 1178, 1535)},
    9: {'A': (895, 1560, 955, 1620), 'B': (972, 1560, 1032, 1620), 'C': (1047, 1560, 1107, 1620), 'D': (1118, 1560, 1178, 1620)},
    10: {'A': (895, 1645, 955, 1705), 'B': (972, 1645, 1032, 1705), 'C': (1047, 1645, 1107, 1705), 'D': (1118, 1645, 1178, 1705)},
}


# Koordinat ROI untuk kotak jawaban Esai.
# Format: { nomor_soal: (x1, y1, x2, y2) }
ESAI_ROI_MAP = {
    1: (100, 1800, 1900, 1950),
    2: (100, 1980, 1900, 2130),
    3: (100, 2160, 1900, 2310),
    4: (100, 2340, 1900, 2490),
    5: (100, 2520, 1900, 2670)
}







# ===========================================================================
# 1. PRA-PEMROSESAN
# ===========================================================================

def preprocess_for_xmark(image_path):
    """
    Membaca dan melakukan pra-pemrosesan gambar kertas soal.

    Returns:
        tuple: (img_color, thresh_binary) atau None jika gagal membaca.
    """
    img = cv2.imread(image_path)
    if img is None:
        return None

    # Standarisasi resolusi (jaga aspek rasio)
    h, w = img.shape[:2]
    target_w = PAPER_W
    target_h = int((target_w / w) * h)
    img = cv2.resize(img, (target_w, target_h))

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # GaussianBlur untuk mengurangi noise sebelum thresholding
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    # Adaptive Threshold: tinta/coretan → piksel putih (nilai 255)
    thresh = cv2.adaptiveThreshold(
        blurred, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        11, 2
    )

    return img, thresh


# ===========================================================================
# 2. PERSPECTIVE TRANSFORM (Luruskan kertas yang miring)
# ===========================================================================

def find_paper_contour(thresh):
    """
    Mencari kontur terbesar yang (diharapkan) merupakan batas kertas.

    Returns:
        np.ndarray | None: Kontur 4 titik sudut kertas, atau None jika tidak ditemukan.
    """
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    # Urutkan kontur dari yang terbesar
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    largest = contours[0]
    
    # Jika ukuran kontur terbesar terlalu kecil (< 20% area gambar),
    # berarti gambar sudah dicrop (tidak ada garis tepi kertas).
    img_area = thresh.shape[0] * thresh.shape[1]
    if cv2.contourArea(largest) < 0.2 * img_area:
        return None
    
    for c in contours[:5]:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4:
            return approx.reshape(4, 2)

    # Jika gagal menemukan segi empat, gunakan bounding box dari kontur terbesar
    x, y, w, h = cv2.boundingRect(largest)
    # Kembalikan 4 sudut bounding box
    rect = np.array([
        [x, y],
        [x + w, y],
        [x + w, y + h],
        [x, y + h]
    ], dtype="float32")
    return rect


def order_points(pts):
    """Mengurutkan 4 titik: top-left, top-right, bottom-right, bottom-left."""
    rect = np.zeros((4, 2), dtype='float32')
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]   # top-left: jumlah x+y terkecil
    rect[2] = pts[np.argmax(s)]   # bottom-right: jumlah x+y terbesar
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]  # top-right
    rect[3] = pts[np.argmax(diff)]  # bottom-left
    return rect


def apply_perspective_transform(img, thresh, corners=None):
    """
    Menerapkan perspective transform untuk meluruskan gambar kertas.

    Jika corners tidak ditemukan, kembalikan gambar apa adanya.

    Returns:
        tuple: (img_warped, thresh_warped)
    """
    if corners is None:
        corners = find_paper_contour(thresh)

    if corners is not None:
        rect = order_points(corners.astype('float32'))
        dst = np.array([
            [0, 0],
            [PAPER_W - 1, 0],
            [PAPER_W - 1, PAPER_H - 1],
            [0, PAPER_H - 1]
        ], dtype='float32')

        M = cv2.getPerspectiveTransform(rect, dst)
        img_warped   = cv2.warpPerspective(img, M, (PAPER_W, PAPER_H))
        thresh_warped = cv2.warpPerspective(thresh, M, (PAPER_W, PAPER_H), flags=cv2.INTER_NEAREST)
        return img_warped, thresh_warped

    # Jika kertas tidak terdeteksi, resize saja ke ukuran standar
    img_r   = cv2.resize(img, (PAPER_W, PAPER_H))
    thresh_r = cv2.resize(thresh, (PAPER_W, PAPER_H), interpolation=cv2.INTER_NEAREST)
    return img_r, thresh_r


# ===========================================================================
# 3. HITUNG PIXEL & TENTUKAN JAWABAN
# ===========================================================================

def count_pixels_in_roi(thresh, x1, y1, x2, y2):
    """
    Menghitung jumlah piksel putih (tinta) dalam sebuah ROI.

    Args:
        thresh: Citra biner (tinta = putih/255).
        x1, y1, x2, y2: Koordinat crop ROI.

    Returns:
        int: Jumlah piksel putih.
    """
    h, w = thresh.shape[:2]
    # Pastikan koordinat tidak keluar batas gambar
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    crop = thresh[y1:y2, x1:x2]
    return int(cv2.countNonZero(crop))

def detect_answer_for_question(q_num, thresh):
    """
    Mendeteksi jawaban satu soal berdasarkan pixel scoring pada ROI.

    Args:
        q_num (int): Nomor soal.
        thresh: Citra biner ternormalisasi.

    Returns:
        str: Huruf jawaban ('A'–'E') atau '-' jika tidak terdeteksi.
    """
    if q_num not in QUESTION_ROI_MAP:
        return '-'

    roi_map = QUESTION_ROI_MAP[q_num]
    pixel_counts = {}

    for option, (x1, y1, x2, y2) in roi_map.items():
        pixel_counts[option] = count_pixels_in_roi(thresh, x1, y1, x2, y2)

    # Jawaban = opsi dengan piksel terbanyak
    best_option = max(pixel_counts, key=pixel_counts.get)
    best_count  = pixel_counts[best_option]

    # Jika semua area hampir kosong (< 20 piksel), kemungkinan belum dijawab
    if best_count < 20:
        return '-'

    return best_option


# ===========================================================================
# 4. FUNGSI UTAMA: Proses semua soal
# ===========================================================================

def get_dynamic_y_rows(thresh_w):
    # Gunakan hanya kolom X=200 hingga 500 agar tidak terganggu garis horizontal panjang
    row_sums = np.sum(thresh_w[1000:1900, 200:500], axis=1)
    # Smooth the profile to merge double peaks
    smoothed = np.convolve(row_sums, np.ones(5)/5, mode='same')
    
    threshold = np.max(smoothed) * 0.2
    peaks = []
    active = False
    start = 0
    for i, val in enumerate(smoothed):
        if val > threshold and not active:
            active = True
            start = i
        elif val <= threshold and active:
            active = False
            peaks.append((start, i))
    if active:
        peaks.append((start, len(smoothed)))
        
    merged = []
    for p in peaks:
        if not merged:
            merged.append(p)
        else:
            if p[0] - merged[-1][1] < 40:
                merged[-1] = (merged[-1][0], p[1])
            else:
                merged.append(p)
                
    # Hilangkan peak yang terlalu dekat dengan atas (biasanya header)
    filtered = []
    for p in merged:
        center = int((p[0]+p[1])/2) + 1000
        if center > 1150: # Soal biasanya mulai di bawah 1150
            filtered.append(center)
            
    return filtered

def get_dynamic_x_cols(thresh_w, x_min, x_max, y_centers, expected_cols=4):
    if not y_centers:
        return []
        
    # Buat mask kosong
    mask = np.zeros_like(thresh_w)
    
    # Hanya aktifkan area di sekitar y_centers (tinggi 40 pixel per baris soal)
    for y in y_centers:
        y1, y2 = max(0, y - 20), min(thresh_w.shape[0], y + 20)
        mask[y1:y2, x_min:x_max] = thresh_w[y1:y2, x_min:x_max]
        
    col_sums = np.sum(mask, axis=0)
    smoothed = np.convolve(col_sums, np.ones(5)/5, mode='same')
    
    # Filter noise kecil
    threshold = np.max(smoothed) * 0.1
    
    peaks = []
    active = False
    start = 0
    for i, val in enumerate(smoothed):
        if val > threshold and not active:
            active = True
            start = i
        elif val <= threshold and active:
            active = False
            peaks.append((start, i))
    if active:
        peaks.append((start, len(smoothed)))
        
    merged = []
    for p in peaks:
        if not merged:
            merged.append(p)
        else:
            if p[0] - merged[-1][1] < 25:
                merged[-1] = (merged[-1][0], p[1])
            else:
                merged.append(p)
                
    centers = [int((p[0]+p[1])/2) for p in merged]
    
    # Filter center yang di luar x_min dan x_max
    centers = [c for c in centers if x_min <= c <= x_max]
    
    # Ambil N kolom terakhir (A, B, C, D) mengabaikan kolom nomor soal jika ada
    if len(centers) > expected_cols:
        return centers[-expected_cols:]
    return centers

def process_batch_pg(image_paths, exam_keys):
    """
    Memproses kumpulan gambar LJK untuk Pilihan Ganda.
    Returns: (results, scored_img)
    """
    from app.models import ExamKey
    import cv2
    
    processed_images = []
    processed_color = []
    for path in image_paths:
        res = preprocess_for_xmark(path)
        if res is not None:
            img, thresh = res
            img_w, thresh_w = apply_perspective_transform(img, thresh)
            processed_images.append(thresh_w)
            processed_color.append(img_w)

    results = []
    
    if not processed_images:
        return results, None
        
    img_ref = processed_images[0]
    color_ref = processed_color[0].copy()
    
    # Menggunakan static QUESTION_ROI_MAP yang sudah dikalibrasi
    dynamic_roi_map = QUESTION_ROI_MAP

    for key in exam_keys:
        q_num = int(key.question_number)
        
        if key.question_type != 'Pilihan Ganda' or q_num not in dynamic_roi_map:
            results.append({
                'question_number': key.question_number,
                'ocr_answer': '-',
                'is_correct': False
            })
            continue

        q_rois = dynamic_roi_map[q_num]
        best_max_val = -1
        best_image_counts = {}

        for thresh_w in processed_images:
            counts = {}
            for option, (x1, y1, x2, y2) in q_rois.items():
                counts[option] = count_pixels_in_roi(thresh_w, x1, y1, x2, y2)
                
            best_option = max(counts, key=counts.get)
            best_count  = counts[best_option]
            
            if best_count > 10 and best_count > best_max_val:
                best_max_val = best_count
                best_image_counts = counts

        if best_max_val > 10:
            final_ans = max(best_image_counts, key=best_image_counts.get)
            
            # Gambar kotak hasil deteksi (hijau jika benar, merah jika salah)
            is_correct = (final_ans == key.correct_answer.upper() if key.correct_answer else False)
            color = (0, 255, 0) if is_correct else (0, 0, 255)
            
            # Gambar semua kotak untuk soal ini dengan warna biru muda
            for opt, (x1, y1, x2, y2) in q_rois.items():
                cv2.rectangle(color_ref, (x1, y1), (x2, y2), (255, 200, 0), 2)
            
            # Highlight kotak jawaban yang dipilih
            sel_x1, sel_y1, sel_x2, sel_y2 = q_rois[final_ans]
            cv2.rectangle(color_ref, (sel_x1, sel_y1), (sel_x2, sel_y2), color, 4)
            cv2.putText(color_ref, final_ans, (sel_x1, sel_y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
            
        else:
            final_ans = '-'
            is_correct = False
            # Gambar kotak kosong dengan warna abu-abu
            for opt, (x1, y1, x2, y2) in q_rois.items():
                cv2.rectangle(color_ref, (x1, y1), (x2, y2), (150, 150, 150), 2)

        results.append({
            'question_number': key.question_number,
            'ocr_answer': final_ans,
            'is_correct': is_correct
        })

    return results, color_ref


def detect_bubble_rows(img, thresh):
    """
    Antarmuka yang kompatibel dengan ocr_engine.py.
    
    CATATAN: Fungsi ini mengembalikan daftar 'baris' dummy agar kompatibel
    dengan pemanggilan di ocr_engine.py. Penilaian aktual dilakukan
    oleh `process_all_pg_questions()`.

    Returns:
        list: Daftar ROI yang tersedia di QUESTION_ROI_MAP.
    """
    return list(QUESTION_ROI_MAP.keys())


def score_pg_row(row_data, thresh, key):
    """
    Antarmuka yang kompatibel dengan ocr_engine.py.

    Args:
        row_data: Nomor soal (int).
        thresh: Citra biner.
        key: Objek kunci jawaban.

    Returns:
        tuple[str, bool]: (jawaban_siswa, is_correct)
    """
    answer = detect_answer_for_question(key.question_number, thresh)
    is_correct = (answer.upper() == key.correct_answer.upper())
    return answer, is_correct


def process_all_pg_questions(thresh, exam_keys):
    """
    Memproses semua soal pilihan ganda sekaligus.

    Args:
        thresh: Citra biner ternormalisasi dari kertas soal.
        exam_keys: List ExamKey dari database.

    Returns:
        list[dict]: Hasil per soal dengan key question_number, ocr_answer, is_correct.
    """
    results = []
    for key in exam_keys:
        if key.question_type != 'Pilihan Ganda':
            continue
        answer = detect_answer_for_question(key.question_number, thresh)
        is_correct = (answer.upper() == key.correct_answer.upper())
        results.append({
            'question_number': key.question_number,
            'ocr_answer': answer,
            'is_correct': is_correct
        })
    return results


# ===========================================================================
# 5. ALAT BANTU KALIBRASI (jalankan manual untuk mencari koordinat ROI)
# ===========================================================================

def calibrate_and_show(image_path, output_path='calibration_output.jpg'):
    """
    Menampilkan gambar dengan grid garis untuk membantu menentukan koordinat ROI.
    Jalankan dari command line:
        python -c "from ml.pg_detector import calibrate_and_show; calibrate_and_show('path/ke/gambar.jpg')"

    Hasil disimpan sebagai file gambar agar bisa dilihat.
    """
    result = preprocess_for_xmark(image_path)
    if result is None:
        print("Gagal membaca gambar.")
        return

    img, thresh = result
    img_w, thresh_w = apply_perspective_transform(img, thresh)

    # Gambar grid garis setiap 50px untuk memudahkan identifikasi koordinat
    viz = img_w.copy()
    for y in range(0, PAPER_H, 50):
        cv2.line(viz, (0, y), (PAPER_W, y), (200, 200, 200), 1)
        cv2.putText(viz, str(y), (5, y+12), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0,0,255), 1)
    for x in range(0, PAPER_W, 100):
        cv2.line(viz, (x, 0), (x, PAPER_H), (200, 200, 200), 1)
        cv2.putText(viz, str(x), (x+2, 15), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0,0,255), 1)

    # Gambar ROI yang sudah terdefinisi
    for q_num, rois in QUESTION_ROI_MAP.items():
        for opt, (x1, y1, x2, y2) in rois.items():
            cv2.rectangle(viz, (x1, y1), (x2, y2), (0, 255, 0), 1)
            cv2.putText(viz, f"Q{q_num}{opt}", (x1+2, y1+12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 200, 0), 1)

    cv2.imwrite(output_path, viz)
    print(f"Hasil kalibrasi disimpan di: {output_path}")
    print(f"Ukuran gambar ternormalisasi: {PAPER_W}x{PAPER_H}")
    print("Buka file tersebut dan catat koordinat (x1,y1,x2,y2) untuk setiap opsi soal.")
