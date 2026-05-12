import numpy as np
from PIL import Image
import io
import base64
import matplotlib.pyplot as plt
import ipywidgets as widgets
from IPython.display import display, HTML, Javascript


# ── Pixel shuffle using a seeded RNG (encrypt: scatter, decrypt: gather) ──────
def shuffle_pixels(arr, key, mode='enc'):
    shape = arr.shape
    flat = arr.flatten()
    indices = np.arange(len(flat))
    np.random.RandomState(key).shuffle(indices)
    result = np.empty_like(flat)
    if mode == 'enc':
        result[indices] = flat
    else:
        result = flat[indices]
    return result.reshape(shape)


# ── Caesar Cipher: shift each pixel value by key, then shuffle positions ──────
def caesar_cipher(arr, key, mode='enc'):
    if mode == 'enc':
        shifted = ((arr.astype(np.int16) + key) % 256).astype(np.uint8)
        return shuffle_pixels(shifted, key, 'enc')
    else:
        unshuffled = shuffle_pixels(arr, key, 'dec')
        return ((unshuffled.astype(np.int16) - key) % 256).astype(np.uint8)


# ── Affine Cipher: apply linear transform f(x) = (a*x + b) mod 256, then shuffle
def affine_cipher(arr, key, mode='enc'):
    a = 5
    b = key
    if mode == 'enc':
        encrypted = ((a * arr.astype(np.int32) + b) % 256).astype(np.uint8)
        return shuffle_pixels(encrypted, key, 'enc')
    else:
        unshuffled = shuffle_pixels(arr, key, 'dec')
        a_inv = pow(a, -1, 256)
        return (a_inv * (unshuffled.astype(np.int32) - b) % 256).astype(np.uint8)


# ── S-Box Cipher: build a random substitution table from key, then shuffle ────
def sbox_cipher(arr, key, mode='enc'):
    state = np.random.RandomState(key)
    sbox = np.arange(256, dtype=np.uint8)
    state.shuffle(sbox)
    if mode == 'enc':
        substituted = sbox[arr]
        return shuffle_pixels(substituted, key, 'enc')
    else:
        unshuffled = shuffle_pixels(arr, key, 'dec')
        inv_sbox = np.zeros(256, dtype=np.uint8)
        inv_sbox[sbox] = np.arange(256)
        return inv_sbox[unshuffled]


# ── Playfair Shuffle ──────────────────────────────────────────────────────────
def playfair_process(arr, key, mode='enc'):
    return shuffle_pixels(arr, key, mode)


# ── Route to the correct cipher based on user selection ───────────────────────
def run_cipher(arr, method, key, mode):
    if method == 'caesar':
        return caesar_cipher(arr, key, mode)
    elif method == 'affine':
        return affine_cipher(arr, key, mode)
    elif method == 'sbox':
        return sbox_cipher(arr, key, mode)
    else:
        return playfair_process(arr, key, mode)


# ── Convert numpy array to PNG bytes in memory ────────────────────────────────
def arr_to_png_bytes(arr):
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format='PNG')
    return buf.getvalue()


# ── Build an HTML download link rendered as a button ─────────────────────────
def make_download_button(arr, filename, label):
    png_bytes = arr_to_png_bytes(arr)
    b64 = base64.b64encode(png_bytes).decode()
    href = f"data:image/png;base64,{b64}"
    html = (
        f'<a href="{href}" download="{filename}" '
        f'style="display:inline-block; margin:4px 6px; padding:7px 18px; '
        f'background:#2ecc71; color:#fff; border-radius:6px; '
        f'text-decoration:none; font-size:13px; font-family:sans-serif;">'
        f'⬇ Download {label}</a>'
    )
    return HTML(html)

# ── Auto download using Colab API (if in Colab) or JS (if local Jupyter) ──────
def auto_download(arr, filename):
    try:
        from google.colab import files
        # Save to disk first for Colab
        Image.fromarray(arr).save(filename)
        files.download(filename)
    except ImportError:
        # Fallback to Javascript for local Jupyter Notebook / JupyterLab
        png_bytes = arr_to_png_bytes(arr)
        b64 = base64.b64encode(png_bytes).decode()
        js = f"""
        var link = document.createElement('a');
        link.href = 'data:image/png;base64,{b64}';
        link.download = '{filename}';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        """
        display(Javascript(js))


# ── UI Widgets ─────────────────────────────────────────────────────────────────
upload_btn = widgets.FileUpload(
    accept='image/*',
    multiple=False,
    description='Upload Image'
)

# Toggle buttons for mode selection (replaces dropdown + clear button)
mode_toggle = widgets.ToggleButtons(
    options=[
        ('Encrypt + Decrypt', 'both'),
        ('Encrypt only',      'enc'),
        ('Decrypt only',      'dec'),
    ],
    value='both',
    description='Mode:',
    style={'button_width': '140px'}
)

method_dropdown = widgets.Dropdown(
    options=[
        ('Caesar',   'caesar'),
        ('Affine',   'affine'),
        ('S-Box',    'sbox'),
        ('Playfair', 'playfair')
    ],
    value='sbox',
    description='Method:'
)

key_input = widgets.BoundedIntText(
    value=128,
    min=1,
    max=9999,
    step=1,
    description='Key:',
    layout=widgets.Layout(width='200px')
)

run_btn = widgets.Button(
    description='Run',
    button_style='success'
)

output_area = widgets.Output()


# ── Main processing callback: runs on every "Run" click ───────────────────────
def process(_):
    with output_area:
        output_area.clear_output(wait=True)

        if not upload_btn.value:
            print("Please upload an image first.")
            return

        # Load the uploaded image and convert to RGB numpy array
        input_file = list(upload_btn.value.values())[0]
        img = Image.open(io.BytesIO(input_file['content'])).convert('RGB')
        img_arr = np.array(img)

        method = method_dropdown.value
        key    = key_input.value
        mode   = mode_toggle.value

        # Branch based on selected mode and collect images + titles to display
        if mode == 'both':
            enc = run_cipher(img_arr, method, key, 'enc')
            dec = run_cipher(enc,     method, key, 'dec')
            titles = ["Original", "Encrypted", "Decrypted"]
            imgs   = [img_arr, enc, dec]
            n_cols = 3

            diff  = np.mean(np.abs(img_arr.astype(np.int16) - enc.astype(np.int16)))
            match = np.all(img_arr == dec)
            print(f"\n{'='*50}")
            print(f"  Method: {method.upper()}  |  Key: {key}  |  Mode: Encrypt + Decrypt")
            print(f"  Avg pixel difference: {diff:.2f} / 255")
            print(f"  Decryption match: {'Yes ✓' if match else 'No ✗'}")
            print(f"{'='*50}")

            # Download buttons for both encrypted and decrypted results
            display(make_download_button(enc, f"encrypted_{method}_key{key}.png", "Encrypted"))
            display(make_download_button(dec, f"decrypted_{method}_key{key}.png", "Decrypted"))
            
            # Auto download both
            auto_download(enc, f"encrypted_{method}_key{key}.png")
            auto_download(dec, f"decrypted_{method}_key{key}.png")

        elif mode == 'enc':
            enc    = run_cipher(img_arr, method, key, 'enc')
            titles = ["Original", "Encrypted"]
            imgs   = [img_arr, enc]
            n_cols = 2

            diff = np.mean(np.abs(img_arr.astype(np.int16) - enc.astype(np.int16)))
            print(f"\n{'='*50}")
            print(f"  Method: {method.upper()}  |  Key: {key}  |  Mode: Encrypt only")
            print(f"  Avg pixel difference: {diff:.2f} / 255")
            print(f"{'='*50}")

            # Download button for the encrypted image
            display(make_download_button(enc, f"encrypted_{method}_key{key}.png", "Encrypted"))
            
            # Auto download
            auto_download(enc, f"encrypted_{method}_key{key}.png")

        else:  # Decrypt only mode
            dec    = run_cipher(img_arr, method, key, 'dec')
            titles = ["Input (Encrypted)", "Decrypted"]
            imgs   = [img_arr, dec]
            n_cols = 2

            print(f"\n{'='*50}")
            print(f"  Method: {method.upper()}  |  Key: {key}  |  Mode: Decrypt only")
            print(f"{'='*50}")

            # Download button for the decrypted image
            display(make_download_button(dec, f"decrypted_{method}_key{key}.png", "Decrypted"))
            
            # Auto download
            auto_download(dec, f"decrypted_{method}_key{key}.png")

        # Display all result images side by side at full width
        fig, axes = plt.subplots(1, n_cols, figsize=(6 * n_cols, 6))
        if n_cols == 1:
            axes = [axes]
        for ax, title, im in zip(axes, titles, imgs):
            ax.imshow(im)
            ax.set_title(title, fontsize=13)
            ax.axis('off')

        plt.tight_layout()
        plt.show()
        print("-" * 50)


run_btn.on_click(process)

# ── Assemble and display the full UI layout ────────────────────────────────────
display(
    widgets.VBox([
        widgets.HBox([upload_btn, method_dropdown, key_input]),
        mode_toggle,
        run_btn,
        output_area
    ])
)