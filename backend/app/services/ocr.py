"""Bounded local English OCR; no image is sent to a cloud provider."""
import io
from PIL import Image, ImageOps
import pytesseract
MAX_PIXELS = 16_000_000
MAX_OCR_PAGES = 10

def image_text(data):
    with Image.open(io.BytesIO(data)) as im:
        if im.width * im.height > MAX_PIXELS:
            raise ValueError('Image exceeds pixel limit')
        im = ImageOps.exif_transpose(im).convert('RGB')
        return pytesseract.image_to_string(im, lang='eng', timeout=20)

def extract_with_ocr(name, data):
    from core import extract
    ext = name.lower().rsplit('.', 1)[-1]
    if ext in {'png','jpg','jpeg','webp'}:
        return [(1,image_text(data))], [1]
    if ext != 'pdf':
        return extract(name,data), []
    import pymupdf
    parts=[]; scanned=[]
    with pymupdf.open(stream=data,filetype='pdf') as pdf:
        if len(pdf)>100: raise ValueError('PDF exceeds 100 pages')
        for i,page in enumerate(pdf,1):
            text=page.get_text()
            if not text.strip():
                if len(scanned)>=MAX_OCR_PAGES: raise ValueError('PDF exceeds 10 OCR pages')
                scale=min(2, (MAX_PIXELS/max(1,page.rect.width*page.rect.height))**0.5 * .95)
                pix=page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False)
                text=image_text(pix.tobytes('png')); scanned.append(i)
            parts.append((i,text))
    return parts,scanned
