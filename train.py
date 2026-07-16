import os
import glob
import cv2
import numpy as np
import xml.etree.ElementTree as ET
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout, Input
from tensorflow.keras.utils import to_categorical
from sklearn.model_selection import train_test_split

def load_data(dataset_path):
    images = []
    labels = []
    
    # Label mapping based on your dataset classes
    label_map = {'pilihan_ganda': 0, 'esai': 1}
    
    xml_files = glob.glob(os.path.join(dataset_path, '*.xml'))
    print(f"Found {len(xml_files)} XML files in {dataset_path}")
    
    for xml_file in xml_files:
        tree = ET.parse(xml_file)
        root = tree.getroot()
        
        img_filename = root.find('filename').text
        img_path = os.path.join(dataset_path, img_filename)
        
        if not os.path.exists(img_path):
            # Sometimes filename in XML differs from actual filename extension
            base_name = os.path.splitext(os.path.basename(xml_file))[0]
            img_path = os.path.join(dataset_path, base_name + ".jpg")
            if not os.path.exists(img_path):
                continue
            
        img = cv2.imread(img_path)
        if img is None:
            continue
            
        # Parse all objects/bounding boxes
        for obj in root.findall('object'):
            name = obj.find('name').text
            if name not in label_map:
                continue
                
            bndbox = obj.find('bndbox')
            xmin = int(float(bndbox.find('xmin').text))
            ymin = int(float(bndbox.find('ymin').text))
            xmax = int(float(bndbox.find('xmax').text))
            ymax = int(float(bndbox.find('ymax').text))
            
            # Crop the bounding box
            crop_img = img[ymin:ymax, xmin:xmax]
            if crop_img.size == 0:
                continue
                
            # Preprocessing (Grayscale + Resize)
            gray = cv2.cvtColor(crop_img, cv2.COLOR_BGR2GRAY)
            # Thresholding (Opsional, sesuai metodologi)
            _, thresh = cv2.threshold(gray, 128, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
            resized = cv2.resize(thresh, (64, 64))
            
            images.append(resized)
            labels.append(label_map[name])
            
    return np.array(images), np.array(labels)

def main():
    print("Loading training data...")
    X_train, y_train = load_data('dataset/train')
    
    print("Loading validation data...")
    X_valid, y_valid = load_data('dataset/valid')
    
    if len(X_train) == 0:
        print("No training data found. Please check your dataset path.")
        return

    # Normalize pixel values
    X_train = X_train.astype('float32') / 255.0
    X_valid = X_valid.astype('float32') / 255.0
    
    # Reshape for CNN (add channel dimension)
    X_train = np.expand_dims(X_train, -1)
    X_valid = np.expand_dims(X_valid, -1)
    
    # One-hot encoding
    num_classes = 2
    y_train = to_categorical(y_train, num_classes)
    y_valid = to_categorical(y_valid, num_classes)
    
    print(f"Training samples: {X_train.shape[0]}")
    print(f"Validation samples: {X_valid.shape[0]}")

    # Build CNN Model
    model = Sequential([
        Input(shape=(64, 64, 1)),
        Conv2D(32, (3, 3), activation='relu'),
        MaxPooling2D((2, 2)),
        Conv2D(64, (3, 3), activation='relu'),
        MaxPooling2D((2, 2)),
        Conv2D(128, (3, 3), activation='relu'),
        MaxPooling2D((2, 2)),
        Flatten(),
        Dense(128, activation='relu'),
        Dropout(0.5),
        Dense(num_classes, activation='softmax')
    ])
    
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
    model.summary()
    
    # Train the model
    print("Starting training...")
    history = model.fit(
        X_train, y_train,
        validation_data=(X_valid, y_valid),
        epochs=15,
        batch_size=32
    )
    
    # Save the model
    model.save('model.keras')
    print("Model saved as model.keras")

if __name__ == '__main__':
    main()
