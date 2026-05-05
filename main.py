import cv2
import numpy as np
import os
from google.colab import files # للرفع في Colab
import matplotlib.pyplot as plt # لعرض الصور

# ==========================================================
# 1) Caesar Cipher
# ==========================================================
def caesar_encrypt(img, key=50):
    return ((img.astype(np.uint16) + key) % 256).astype(np.uint8)

def caesar_decrypt(img, key=50):
    return ((img.astype(np.int16) - key) % 256).astype(np.uint8)

# ==========================================================
# 2) Affine Cipher
# ==========================================================
def egcd(a, b):
    if a == 0: return b, 0, 1
    g, x1, y1 = egcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    return g, x, y

def mod_inverse(a, m=256):
    g, x, y = egcd(a, m)
    if g != 1: raise ValueError("a has no modular inverse")
    return x % m

def affine_encrypt(img, a=5, b=8):
    return ((a * img.astype(np.uint16) + b) % 256).astype(np.uint8)

def affine_decrypt(img, a=5, b=8):
    inv_a = mod_inverse(a, 256)
    return ((inv_a * (img.astype(np.int16) - b)) % 256).astype(np.uint8)

# ==========================================================
# 3) S-Box Cipher
# ==========================================================
def generate_sbox(seed=42):
    np.random.seed(seed)
    sbox = np.arange(256, dtype=np.uint8)
    np.random.shuffle(sbox)
    inv_sbox = np.zeros(256, dtype=np.uint8)
    for i in range(256): inv_sbox[sbox[i]] = i
    return sbox, inv_sbox

def sbox_encrypt(img, sbox):
    return sbox[img]

def sbox_decrypt(img, inv_sbox):
    return inv_sbox[img]

# ==========================================================
# 4) Playfair Cipher (HEX-Based)
# ==========================================================
HEX_ALPHABET = "0123456789ABCDEF"

def generate_playfair_matrix(key="A1B2C3D4"):
    key = key.upper()
    filtered_key = ""
    for ch in key:
        if ch in HEX_ALPHABET and ch not in filtered_key: filtered_key += ch
    for ch in HEX_ALPHABET:
        if ch not in filtered_key: filtered_key += ch
    return np.array(list(filtered_key)).reshape(4, 4)

def find_position(matrix, ch):
    for r in range(4):
        for c in range(4):
            if matrix[r, c] == ch: return r, c
    return None

def playfair_process_text(hex_text, matrix, mode='enc'):
    if len(hex_text) % 2 != 0: hex_text += "0"
    result = ""
    shift = 1 if mode == 'enc' else -1
    for i in range(0, len(hex_text), 2):
        a, b = hex_text[i], hex_text[i+1]
        r1, c1 = find_position(matrix, a)
        r2, c2 = find_position(matrix, b)
        if r1 == r2:
            result += matrix[r1, (c1 + shift) % 4] + matrix[r2, (c2 + shift) % 4]
        elif c1 == c2:
            result += matrix[(r1 + shift) % 4, c1] + matrix[(r2 + shift) % 4, c2]
        else:
            result += matrix[r1, c2] + matrix[r2, c1]
    return result

# ==========================================================
# MAIN PROGRAM
# ==========================================================
def main():
    print("--- برنامج تشفير الصور (نسخة Notebook) ---")
    
    # 1. اختيار الخوارزمية
    print("\nاختر الخوارزمية المطلوبة:")
    print("1) Caesar Cipher")
    print("2) Affine Cipher")
    print("3) S-Box Cipher")
    print("4) Playfair Cipher")
    algo_choice = input("ادخل الرقم (1-4): ")

    # 2. اختيار العملية
    print("\nاختر العملية:")
    print("1) Encryption (تشفير)")
    print("2) Decryption (فك تشفير)")
    op_choice = input("ادخل الرقم (1-2): ")

    # 3. رفع الصورة
    print("\nبرجاء رفع الصورة من جهازك:")
    uploaded = files.upload()
    if not uploaded:
        print("لم يتم رفع أي ملف!")
        return
    
    img_path = list(uploaded.keys())[0]
    img = cv2.imread(img_path)
    
    if img is None:
        print("خطأ في قراءة الصورة!")
        return

    # تحويل الصورة لـ RGB للعرض بشكل صحيح بـ matplotlib
    img_display = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    shape = img.shape
    output_img = None
    output_name = ""

    # تنفيذ الخوارزمية
    if algo_choice == '1': 
        if op_choice == '1':
            output_img = caesar_encrypt(img)
            output_name = "caesar_encrypted.png"
        else:
            output_img = caesar_decrypt(img)
            output_name = "caesar_decrypted.png"

    elif algo_choice == '2':
        if op_choice == '1':
            output_img = affine_encrypt(img)
            output_name = "affine_encrypted.png"
        else:
            output_img = affine_decrypt(img)
            output_name = "affine_decrypted.png"

    elif algo_choice == '3':
        sbox, inv_sbox = generate_sbox()
        if op_choice == '1':
            output_img = sbox_encrypt(img, sbox)
            output_name = "sbox_encrypted.png"
        else:
            output_img = sbox_decrypt(img, inv_sbox)
            output_name = "sbox_decrypted.png"

    elif algo_choice == '4':
        matrix = generate_playfair_matrix()
        hex_data = img.tobytes().hex().upper()
        if op_choice == '1':
            print("جاري المعالجة...")
            res_hex = playfair_process_text(hex_data, matrix, 'enc')
            output_name = "playfair_encrypted.png"
        else:
            print("جاري المعالجة...")
            res_hex = playfair_process_text(hex_data, matrix, 'dec')
            output_name = "playfair_decrypted.png"
        
        img_bytes_out = bytes.fromhex(res_hex)
        output_img = np.frombuffer(img_bytes_out, dtype=np.uint8).reshape(shape)

    # 4. النتيجة
    if output_img is not None:
        cv2.imwrite(output_name, output_img)
        print(f"\n[+] تمت العملية! تم حفظ الصورة كـ: {output_name}")
        
        # تنزيل (Download) الصورة تلقائياً لجهاز المستخدم
        try:
            files.download(output_name)
            print(f"[+] جاري تنزيل الصورة: {output_name}")
        except Exception as e:
            print(f"ملاحظة: التنزيل التلقائي يعمل فقط داخل Google Colab: {e}")

        # عرض الصور داخل الـ Notebook
        plt.figure(figsize=(10, 5))
        plt.subplot(1, 2, 1)
        plt.title("Original Image")
        plt.imshow(img_display)
        plt.axis('off')

        plt.subplot(1, 2, 2)
        plt.title("Output Image")
        # تحويل ناتج المعالجة لـ RGB للعرض
        out_display = cv2.cvtColor(output_img, cv2.COLOR_BGR2RGB)
        plt.imshow(out_display)
        plt.axis('off')
        plt.show()
    else:
        print("حدث خطأ ما!")

if __name__ == "__main__":
    main()