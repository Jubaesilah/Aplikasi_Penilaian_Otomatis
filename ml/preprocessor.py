import cv2


def preprocess_image(image_path, target_width=1024):
    """
    Pra-pemrosesan citra sebelum dianalisis.

    Langkah:
    1. Baca gambar dari path.
    2. Standarisasi resolusi ke lebar `target_width` px agar
       parameter ukuran kontur tetap konsisten (tidak bergantung kamera).
    3. Konversi ke Grayscale.
    4. Adaptive Thresholding (tinta/pensil hitam => piksel putih di citra biner).

    Args:
        image_path (str): Path absolut ke file gambar.
        target_width (int): Lebar target resize (default: 1024px).

    Returns:
        tuple: (img_resized, gray, thresh) atau None jika gambar tidak terbaca.
    """
    img = cv2.imread(image_path)
    if img is None:
        return None

    # Standarisasi resolusi
    h, w = img.shape[:2]
    new_h = int((target_width / w) * h)
    img_resized = cv2.resize(img, (target_width, new_h))

    gray = cv2.cvtColor(img_resized, cv2.COLOR_BGR2GRAY)

    # Adaptive Thresholding supaya tahan terhadap variasi pencahayaan
    thresh = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        11, 2
    )

    return img_resized, gray, thresh
