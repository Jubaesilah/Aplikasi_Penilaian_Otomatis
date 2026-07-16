import cv2
import numpy as np
import os
from tensorflow.keras.models import load_model


class CNNClassifier:
    """
    Memuat dan menjalankan model CNN yang telah dilatih.

    Model digunakan untuk memvalidasi apakah sebuah potongan
    citra merupakan area pilihan ganda (`pilihan_ganda`) atau tulisan esai
    (`esai`).
    """

    LABELS = ['Pilihan Ganda', 'Esai']
    INPUT_SIZE = (64, 64)

    def __init__(self, model_path='model.keras'):
        """
        Args:
            model_path (str): Path ke file model Keras.
        """
        self.model = None
        if os.path.exists(model_path):
            self.model = load_model(model_path)
            print(f"[CNNClassifier] Model berhasil dimuat dari: {model_path}")
        else:
            print(f"[CNNClassifier] Peringatan: File model '{model_path}' tidak ditemukan.")

    @property
    def is_ready(self):
        """Mengembalikan True jika model sudah dimuat."""
        return self.model is not None

    def predict(self, cropped_thresh):
        """
        Mengklasifikasikan sebuah potongan citra threshold.

        Args:
            cropped_thresh (np.ndarray): Citra grayscale/threshold hasil crop.

        Returns:
            str: Label kelas prediksi atau pesan error jika model belum dimuat.
        """
        if not self.is_ready:
            return "Model belum dilatih"

        resized = cv2.resize(cropped_thresh, self.INPUT_SIZE)
        normalized = resized.astype('float32') / 255.0
        input_data = np.expand_dims(normalized, axis=[0, -1])  # (1, 64, 64, 1)

        prediction = self.model.predict(input_data, verbose=0)
        class_idx = int(np.argmax(prediction))

        return self.LABELS[class_idx]
