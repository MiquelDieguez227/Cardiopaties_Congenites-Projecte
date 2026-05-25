from PIL import Image, UnidentifiedImageError
from flask import current_app
import os

MAX_WIDTH = 1200
JPEG_QUALITY = 85
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


def optimize_image(filepath):
    """Redimensiona i comprimeix una imatge in-place.
    Retorna ruta final si OK, None si la imatge és invàlida (i elimina el fitxer)."""
    if not os.path.isfile(filepath):
        return None

    if os.path.getsize(filepath) > MAX_FILE_SIZE:
        current_app.logger.warning("Imatge massa gran (%s)", filepath)
        try:
            os.remove(filepath)
        except OSError:
            pass
        return None

    try:
        with Image.open(filepath) as verify_img:
            verify_img.verify()
    except (UnidentifiedImageError, OSError, Exception) as e:
        current_app.logger.warning("Imatge invàlida (%s): %s", filepath, e)
        try:
            os.remove(filepath)
        except OSError:
            pass
        return None

    try:
        img = Image.open(filepath)

        if img.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode in ('RGBA', 'LA') else None)
            img = background

        if img.width > MAX_WIDTH:
            new_height = int(img.height * MAX_WIDTH / img.width)
            img = img.resize((MAX_WIDTH, new_height), Image.LANCZOS)

        base, _ = os.path.splitext(filepath)
        new_path = base + '.jpg'
        img.save(new_path, 'JPEG', quality=JPEG_QUALITY, optimize=True)

        if new_path != filepath and os.path.exists(filepath):
            os.remove(filepath)

        return new_path
    except Exception as e:
        current_app.logger.error("Optimització imatge fallat (%s): %s", filepath, e)
        try:
            os.remove(filepath)
        except OSError:
            pass
        return None
