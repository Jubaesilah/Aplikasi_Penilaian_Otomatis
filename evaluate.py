import os
import glob
import cv2
import xml.etree.ElementTree as ET
from ml.cnn_classifier import CNNClassifier

def main():
    print("Mengevaluasi model pada dataset test...")
    dataset_path = 'dataset/test'
    xml_files = glob.glob(os.path.join(dataset_path, '*.xml'))
    
    if not xml_files:
        print("Tidak ada file XML di folder dataset/test.")
        return
        
    classifier = CNNClassifier()
    if not classifier.is_ready:
        print("Model belum dilatih!")
        return

    label_map = {'pilihan_ganda': 'Pilihan Ganda', 'esai': 'Esai'}
    
    total_samples = 0
    correct_predictions = 0

    for xml_file in xml_files:
        tree = ET.parse(xml_file)
        root = tree.getroot()
        
        img_filename = root.find('filename').text
        img_path = os.path.join(dataset_path, img_filename)
        
        if not os.path.exists(img_path):
            base_name = os.path.splitext(os.path.basename(xml_file))[0]
            img_path = os.path.join(dataset_path, base_name + ".jpg")
            if not os.path.exists(img_path):
                continue
                
        img = cv2.imread(img_path)
        if img is None:
            continue
            
        print(f"\nFile: {os.path.basename(img_path)}")
        
        for obj in root.findall('object'):
            name = obj.find('name').text
            if name not in label_map:
                continue
                
            true_label = label_map[name]
            
            bndbox = obj.find('bndbox')
            xmin = int(float(bndbox.find('xmin').text))
            ymin = int(float(bndbox.find('ymin').text))
            xmax = int(float(bndbox.find('xmax').text))
            ymax = int(float(bndbox.find('ymax').text))
            
            crop_img = img[ymin:ymax, xmin:xmax]
            if crop_img.size == 0:
                continue
                
            gray = cv2.cvtColor(crop_img, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 128, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
            
            prediction = classifier.predict(thresh)
            
            total_samples += 1
            is_correct = prediction == true_label
            if is_correct:
                correct_predictions += 1
                
            status = "BENAR" if is_correct else "SALAH"
            print(f"  - Asli: {true_label:<15} | Prediksi: {prediction:<15} -> {status}")
            
    if total_samples > 0:
        accuracy = (correct_predictions / total_samples) * 100
        print(f"\n--- HASIL EVALUASI ---")
        print(f"Total Sampel Uji: {total_samples}")
        print(f"Prediksi Benar  : {correct_predictions}")
        print(f"Akurasi         : {accuracy:.2f}%")

if __name__ == '__main__':
    main()
