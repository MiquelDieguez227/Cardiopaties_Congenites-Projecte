"""Helpers per convertir HTML del Quill a text pla."""
import re
import html as _html


def html_to_text(html):
    """Converteix HTML a text pla mantenint salts de línia.

    Útil per captions d'Instagram, emails text/plain, etc.
    - <br>, </p>, </div>, </li>, </h*> → salt de línia
    - <li> → "• "
    - Altres tags → eliminats
    - Entitats HTML decodificades
    - Whitespace col·lapsat (preserva \n)
    """
    if not html:
        return ''
    text = re.sub(r'<\s*br\s*/?\s*>', '\n', html, flags=re.IGNORECASE)
    text = re.sub(r'<\s*/\s*(p|div|h[1-6]|tr)\s*>', '\n\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<\s*/\s*li\s*>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<\s*li[^>]*>', '• ', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    text = _html.unescape(text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n[ \t]+', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()
