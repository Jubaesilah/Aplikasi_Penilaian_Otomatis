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
# Nilai ini HARUS dikalibrasi sesuai kertas soal Anda.
# Definisikan koordinat dasar (tanpa shift)
vis_x_left = [515, 685, 855, 1025]
vis_x_right = [1120, 1290, 1460, 1630]
vis_slope = -217 / 810.0

QUESTION_ROI_MAP = {}
VISUAL_ROI_MAP = {}
_y_centers = [895, 985, 1075, 1165, 1255, 1345, 1435, 1525, 1615, 1705]

# Kolom Kiri (Soal 1 - 10)
for i in range(1, 11):
    yc = _y_centers[i-1]
    
    x_offset = int(vis_slope * (yc - 895))
    xs = [x + x_offset for x in vis_x_left]
    
    # Grading (Kotak lebih kecil, 30x30, fokus di tengah huruf)
    QUESTION_ROI_MAP[i] = {
        'A': (xs[0]-15, yc-15, xs[0]+15, yc+15),
        'B': (xs[1]-15, yc-15, xs[1]+15, yc+15),
        'C': (xs[2]-15, yc-15, xs[2]+15, yc+15),
        'D': (xs[3]-15, yc-15, xs[3]+15, yc+15),
    }
    
    # Visual (Kotak 50x50 membingkai huruf)
    VISUAL_ROI_MAP[i] = {
        'A': (xs[0]-25, yc-25, xs[0]+25, yc+25),
        'B': (xs[1]-25, yc-25, xs[1]+25, yc+25),
        'C': (xs[2]-25, yc-25, xs[2]+25, yc+25),
        'D': (xs[3]-25, yc-25, xs[3]+25, yc+25),
    }

# Kolom Kanan (Soal 11 - 20)
for i in range(11, 21):
    yc = _y_centers[i-11]
    
    x_offset = int(vis_slope * (yc - 895))
    xs = [x + x_offset for x in vis_x_right]
    
    # Grading (Kotak lebih kecil)
    QUESTION_ROI_MAP[i] = {
        'A': (xs[0]-15, yc-15, xs[0]+15, yc+15),
        'B': (xs[1]-15, yc-15, xs[1]+15, yc+15),
        'C': (xs[2]-15, yc-15, xs[2]+15, yc+15),
        'D': (xs[3]-15, yc-15, xs[3]+15, yc+15),
    }
    
    # Visual
    VISUAL_ROI_MAP[i] = {
        'A': (xs[0]-25, yc-25, xs[0]+25, yc+25),
        'B': (xs[1]-25, yc-25, xs[1]+25, yc+25),
        'C': (xs[2]-25, yc-25, xs[2]+25, yc+25),
        'D': (xs[3]-25, yc-25, xs[3]+25, yc+25),
    }


# Peta Koordinat (x1, y1, x2, y2) untuk kotak tulisan tangan Esai
ESAI_ROI_MAP = {
    1: (300, 1920, 1700, 2050),
    2: (300, 2050, 1700, 2180),
    3: (300, 2180, 1700, 2310),
    4: (300, 2310, 1700, 2440),
    5: (300, 2440, 1700, 2570),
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

def find_paper_contour(img):
    """
    Mencari kontur terbesar yang merupakan batas kertas (putih di atas latar gelap).
    """
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (9, 9), 0)
    # Gunakan THRESH_BINARY + THRESH_OTSU agar kertas putih jadi putih (255)
    _, thresh_paper = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

    contours, _ = cv2.findContours(thresh_paper, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    # Urutkan kontur dari yang terbesar
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    largest = contours[0]
    
    # Jika ukuran kontur terbesar terlalu kecil (< 20% area gambar),
    # berarti gambar sudah dicrop (tidak ada garis tepi kertas).
    img_area = img.shape[0] * img.shape[1]
    if cv2.contourArea(largest) < 0.2 * img_area:
        return None
    
    for c in contours[:5]:
        if cv2.contourArea(c) < 0.2 * img_area:
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4:
            return approx.reshape(4, 2)

    # Jika gagal menemukan segi empat yang besar, gunakan bounding box dari kontur terbesar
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
    """
    if corners is None:
        corners = find_paper_contour(img)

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


def auto_calibrate_grid_morphology(thresh_w):
    """
    Kalibrasi dinamis dengan Morphology OpenCV untuk mengekstrak garis tabel murni.
    Menghilangkan gangguan dari coretan/tulisan tangan siswa.
    """
    from scipy.signal import find_peaks
    import numpy as np
    import cv2

    # 1. Deteksi Garis Vertikal (Kolom)
    vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
    vertical_lines = cv2.morphologyEx(thresh_w, cv2.MORPH_OPEN, vertical_kernel, iterations=2)
    
    col_sums = np.sum(vertical_lines[600:1300, :], axis=0)
    threshold_x = np.max(col_sums) * 0.15
    x_peaks, _ = find_peaks(col_sums, distance=70, height=threshold_x)
    
    vis_x_left = [515, 685, 855, 1025] # Fallback
    vis_x_right = [1120, 1290, 1460, 1630] # Fallback
    
    if len(x_peaks) >= 8:
        diffs = np.diff(x_peaks)
        max_gap_idx = np.argmax(diffs)
        
        left_lines = x_peaks[:max_gap_idx+1]
        right_lines = x_peaks[max_gap_idx+1:]
        
        # Ekstrak center kolom dari jarak antar garis (Ambil 4 jarak terakhir)
        if len(left_lines) >= 5:
            vis_x_left = [int((left_lines[i] + left_lines[i+1])/2) for i in range(len(left_lines)-4, len(left_lines)-1)]
            # Tambahkan 1 lagi karena range() di atas hanya mengambil 3
            vis_x_left = [int((left_lines[i] + left_lines[i+1])/2) for i in range(len(left_lines)-5, len(left_lines)-1)]
        
        if len(right_lines) >= 5:
            vis_x_right = [int((right_lines[i] + right_lines[i+1])/2) for i in range(len(right_lines)-5, len(right_lines)-1)]

    # 2. Deteksi Garis Horizontal (Baris)
    horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
    horizontal_lines = cv2.morphologyEx(thresh_w, cv2.MORPH_OPEN, horizontal_kernel, iterations=2)
    
    # Ambil sampel dari area tabel kiri atas untuk mencari jarak baris (cari dari Y=200 sampai 1500)
    row_sums = np.sum(horizontal_lines[200:1500, 200:900], axis=1)
    threshold_y = np.max(row_sums) * 0.15
    y_peaks, _ = find_peaks(row_sums, distance=50, height=threshold_y)
    y_peaks = y_peaks + 200
    
    y_centers = [895, 985, 1075, 1165, 1255, 1345, 1435, 1525, 1615, 1705] # Fallback
    if len(y_peaks) >= 5:
        diffs = np.diff(y_peaks)
        spacing = np.median(diffs)
        
        # Ekstrak puncak yang memiliki jarak seragam (garis-garis tabel)
        table_y = []
        for i in range(len(diffs)):
            if abs(diffs[i] - spacing) < 20:
                if not table_y:
                    table_y.append(y_peaks[i])
                table_y.append(y_peaks[i+1])
                
        if table_y and 50 < spacing < 200:
            # Baris pertama soal berada di bawah garis tabel pertama (header)
            q1_line = table_y[0]
            # Center baris adalah tepat di tengah-tengah antar garis horizontal
            y_centers = [int(q1_line + (spacing/2) + i * spacing) for i in range(10)]
            
    # 3. Generate ROI MAPS
    dynamic_question_map = {}
    dynamic_vis_map = {}
    
    # Kolom Kiri
    for i in range(1, 11):
        yc = y_centers[i-1]
        xs = vis_x_left
        dynamic_question_map[i] = {
            'A': (xs[0]-15, yc-15, xs[0]+15, yc+15),
            'B': (xs[1]-15, yc-15, xs[1]+15, yc+15),
            'C': (xs[2]-15, yc-15, xs[2]+15, yc+15),
            'D': (xs[3]-15, yc-15, xs[3]+15, yc+15),
        }
        dynamic_vis_map[i] = {
            'A': (xs[0]-25, yc-25, xs[0]+25, yc+25),
            'B': (xs[1]-25, yc-25, xs[1]+25, yc+25),
            'C': (xs[2]-25, yc-25, xs[2]+25, yc+25),
            'D': (xs[3]-25, yc-25, xs[3]+25, yc+25),
        }
        
    # Kolom Kanan
    for i in range(11, 21):
        yc = y_centers[i-11]
        xs = vis_x_right
        dynamic_question_map[i] = {
            'A': (xs[0]-15, yc-15, xs[0]+15, yc+15),
            'B': (xs[1]-15, yc-15, xs[1]+15, yc+15),
            'C': (xs[2]-15, yc-15, xs[2]+15, yc+15),
            'D': (xs[3]-15, yc-15, xs[3]+15, yc+15),
        }
        dynamic_vis_map[i] = {
            'A': (xs[0]-25, yc-25, xs[0]+25, yc+25),
            'B': (xs[1]-25, yc-25, xs[1]+25, yc+25),
            'C': (xs[2]-25, yc-25, xs[2]+25, yc+25),
            'D': (xs[3]-25, yc-25, xs[3]+25, yc+25),
        }
        
    return dynamic_question_map, dynamic_vis_map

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
    
    # Generate peta ROI dinamis menggunakan Morphological Calibration
    dynamic_roi_map, dynamic_vis_map = auto_calibrate_grid_morphology(img_ref)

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
        vis_rois = dynamic_vis_map.get(q_num, q_rois)
        best_max_val = -1
        best_image_counts = {}

        for thresh_w in processed_images:
            counts = {}
            for option, (x1, y1, x2, y2) in q_rois.items():
                counts[option] = count_pixels_in_roi(thresh_w, x1, y1, x2, y2)
                
            best_option = max(counts, key=counts.get)
            best_count  = counts[best_option]
            
            if best_count > 8 and best_count > best_max_val:
                best_max_val = best_count
                best_image_counts = counts

        if best_max_val > 8:
            final_ans = max(best_image_counts, key=best_image_counts.get)
            
            # Gambar kotak hasil deteksi (hijau jika benar, merah jika salah)
            is_correct = (final_ans == key.correct_answer.upper() if key.correct_answer else False)
            color = (0, 255, 0) if is_correct else (0, 0, 255)
            
            # Gambar semua kotak untuk soal ini dengan warna biru muda
            for opt, (x1, y1, x2, y2) in vis_rois.items():
                cv2.rectangle(color_ref, (x1, y1), (x2, y2), (255, 200, 0), 2)
            
            # Highlight kotak jawaban yang dipilih
            sel_x1, sel_y1, sel_x2, sel_y2 = vis_rois[final_ans]
            cv2.rectangle(color_ref, (sel_x1, sel_y1), (sel_x2, sel_y2), color, 4)
            cv2.putText(color_ref, final_ans, (sel_x1, sel_y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
            
        else:
            final_ans = '-'
            is_correct = False
            # Gambar kotak kosong dengan warna abu-abu
            for opt, (x1, y1, x2, y2) in vis_rois.items():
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
