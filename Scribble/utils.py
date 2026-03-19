import numpy as np
import pytesseract
from PIL import Image, ImageOps

try:
    import cv2
except ImportError:
    cv2 = None


# FIX 4 & 5: Original enhance_image() used only PIL (ignored opencv-python in requirements).
# Original extract_text() was a stub returning hardcoded fake text — no real OCR ran.
# Both functions are now fully implemented with OpenCV fallback.


def enhance_image(image):
    """
    Enhance a numpy image array for better OCR accuracy.

    Uses OpenCV if available, otherwise Pillow fallback.
    """
    if not isinstance(image, np.ndarray):
        image = np.array(image)

    if cv2 is not None:
        # Ensure we have a 3-channel image before converting
        if image.ndim == 2:
            bgr = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        else:
            bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        # Step 1 – Grayscale
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

        # Step 2 – CLAHE (adaptive contrast enhancement)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        contrast = clahe.apply(gray)

        # Step 3 – Denoise
        denoised = cv2.fastNlMeansDenoising(contrast, h=15, templateWindowSize=7, searchWindowSize=21)

        # Step 4 – Adaptive threshold (binarize for OCR)
        binary = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            blockSize=31,
            C=10,
        )

        return binary

    # Pillow fallback (less precise but avoids cv2 dependency issues)
    pil = Image.fromarray(image)
    pil = ImageOps.grayscale(pil)
    pil = ImageOps.autocontrast(pil)
    pil = pil.point(lambda p: 255 if p > 128 else 0)
    return np.array(pil)


def extract_text(image):
    """
    Extract text from an enhanced (grayscale/binary) numpy image using Tesseract OCR.
    Returns the raw OCR string.
    """
    if not isinstance(image, np.ndarray):
        image = np.array(image)

    # Add a small border so Tesseract doesn't clip edge characters
    if cv2 is not None:
        padded = cv2.copyMakeBorder(image, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    else:
        pil = Image.fromarray(image)
        padded = ImageOps.expand(pil, border=20, fill='white')
        padded = np.array(padded)

    # OEM 3 = LSTM engine; PSM 6 = uniform block of text
    custom_config = r"--oem 3 --psm 6"
    raw = pytesseract.image_to_string(padded, config=custom_config)

    # Clean up excessive blank lines
    lines = [line.strip() for line in raw.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned
