from flask_mail import Message
from flask import url_for, current_app, request
from utils.html import html_to_text
import os
import mimetypes


def send_email(mail_instance, subject, recipients, html_body, inline_images=None):
    """Envia un email HTML. inline_images: llista de (cid, filepath)."""
    try:
        msg = Message(subject, recipients=recipients, html=html_body)
        for cid, filepath in (inline_images or []):
            if not filepath or not os.path.isfile(filepath):
                continue
            ctype, _ = mimetypes.guess_type(filepath)
            ctype = ctype or 'application/octet-stream'
            with open(filepath, 'rb') as f:
                data = f.read()
            msg.attach(
                filename=os.path.basename(filepath),
                content_type=ctype,
                data=data,
                disposition='inline',
                headers={'Content-ID': f'<{cid}>', 'X-Attachment-Id': cid},
            )
        mail_instance.send(msg)
        return True
    except Exception as e:
        current_app.logger.error("Error enviant email a %s: %s", recipients, e)
        return False


def _static_filepath(rel_url):
    """Donat /static/xxx retorna path absolut al disc. Retorna None si no aplica."""
    if not rel_url or not rel_url.startswith('/static/'):
        return None
    static_folder = current_app.static_folder
    sub = rel_url[len('/static/'):]
    path = os.path.join(static_folder, sub)
    return path if os.path.isfile(path) else None


def _abs_url(path):
    """Converteix path relatiu (/static/...) a URL absoluta usant host de la request."""
    if not path:
        return ''
    if path.startswith('http://') or path.startswith('https://'):
        return path
    try:
        return request.host_url.rstrip('/') + path
    except Exception:
        return path


def get_newsletter_email_html(noticia, url_noticia, token_baixa):
    """Plantilla HTML per notificar una nova notícia als subscriptors.
    Retorna (html, inline_images) — inline_images = [(cid, filepath), ...]."""
    url_baixa = url_for('newsletter.baixa', token=token_baixa, _external=True)
    titol = getattr(noticia, 'titol', '') or 'Nova notícia'
    contingut_raw = getattr(noticia, 'contingut', '') or ''
    preview = html_to_text(contingut_raw).strip()
    if len(preview) > 220:
        preview = preview[:220].rsplit(' ', 1)[0] + '…'

    inline_images = []

    # Logo — sempre disc local, incrustat com CID
    logo_path = _static_filepath('/static/img/logo_amcte.jpg')
    if logo_path:
        inline_images.append(('logo_amcte', logo_path))
        logo_src = 'cid:logo_amcte'
    else:
        logo_src = _abs_url(url_for('static', filename='img/logo_amcte.jpg'))

    # Hero image notícia
    imatge_raw = getattr(noticia, 'imatge_url', '') or ''
    hero_src = ''
    if imatge_raw.startswith('http://') or imatge_raw.startswith('https://'):
        hero_src = imatge_raw
    elif imatge_raw:
        hero_path = _static_filepath(imatge_raw)
        if hero_path:
            inline_images.append(('hero_img', hero_path))
            hero_src = 'cid:hero_img'

    hero_img = ''
    if hero_src:
        hero_img = f'''
        <tr>
          <td style="padding:0;">
            <img src="{hero_src}" alt="" width="600"
                 style="display:block;width:100%;max-width:600px;height:auto;border:0;outline:none;text-decoration:none;">
          </td>
        </tr>'''

    html = f"""<!DOCTYPE html>
<html lang="ca">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{titol}</title>
</head>
<body style="margin:0;padding:0;background:#f4f4f7;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif;color:#1f2937;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#f4f4f7;">
  <tr>
    <td align="center" style="padding:32px 16px;">
      <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"
             style="max-width:600px;width:100%;background:#ffffff;border-radius:14px;overflow:hidden;
                    box-shadow:0 4px 20px rgba(0,0,0,0.06);">

        <tr>
          <td style="background:linear-gradient(135deg,#d32f2f 0%,#b91c1c 100%);padding:28px 30px;text-align:center;">
            <img src="{logo_src}" alt="AMCTE" width="64" height="64"
                 style="display:inline-block;width:64px;height:64px;border-radius:50%;border:3px solid rgba(255,255,255,0.3);background:#fff;">
            <h1 style="margin:14px 0 4px;color:#ffffff;font-size:22px;font-weight:700;letter-spacing:0.5px;">
              AMCTE
            </h1>
            <p style="margin:0;color:#fce4e4;font-size:13px;letter-spacing:1px;text-transform:uppercase;">
              Associació Mima el Cor · Terres de l'Ebre
            </p>
          </td>
        </tr>

        {hero_img}

        <tr>
          <td style="padding:36px 36px 16px;">
            <p style="margin:0 0 8px;color:#d32f2f;font-size:12px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;">
              📰 Nova publicació
            </p>
            <h2 style="margin:0 0 16px;color:#111827;font-size:26px;font-weight:700;line-height:1.25;">
              {titol}
            </h2>
            {f'<p style="margin:0 0 24px;color:#4b5563;font-size:15px;line-height:1.65;">{preview}</p>' if preview else ''}
          </td>
        </tr>

        <tr>
          <td style="padding:0 36px 36px;" align="left">
            <table role="presentation" cellpadding="0" cellspacing="0" border="0">
              <tr>
                <td style="border-radius:8px;background:#d32f2f;">
                  <a href="{url_noticia}"
                     style="display:inline-block;padding:13px 32px;color:#ffffff;font-size:15px;font-weight:600;
                            text-decoration:none;border-radius:8px;">
                    Llegir notícia completa →
                  </a>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <tr>
          <td style="padding:0 36px 28px;">
            <div style="border-top:1px solid #e5e7eb;"></div>
          </td>
        </tr>

        <tr>
          <td style="padding:0 36px 32px;text-align:center;">
            <p style="margin:0 0 8px;color:#9ca3af;font-size:12px;line-height:1.6;">
              Rebeu aquest correu perquè esteu subscrits al butlletí d'AMCTE.
            </p>
            <p style="margin:0;font-size:12px;">
              <a href="{url_baixa}" style="color:#d32f2f;text-decoration:none;font-weight:600;">
                Donar-se de baixa
              </a>
            </p>
          </td>
        </tr>

      </table>
      <p style="margin:18px 0 0;color:#9ca3af;font-size:11px;">
        © AMCTE - Mima el Cor · Terres de l'Ebre
      </p>
    </td>
  </tr>
</table>
</body>
</html>"""
    return html, inline_images


def get_benvinguda_newsletter_html(token_baixa):
    """Plantilla HTML de benvinguda al newsletter."""
    url_baixa = url_for('newsletter.baixa', token=token_baixa, _external=True)
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">
      <div style="background:#d32f2f;color:white;padding:20px;text-align:center;">
        <h2>AMCTE - Associació Mima el Cor</h2>
        <p style="margin:0;font-size:14px;opacity:0.8;">Terres de l'Ebre</p>
      </div>
      <div style="padding:30px;">
        <h3>Gràcies per subscriure't!</h3>
        <p>A partir d'ara rebreu un correu cada cop que publiquem una nova notícia
           relacionada amb l'associació Mima el Cor a les Terres de l'Ebre.</p>
        <hr style="margin:30px 0;border:none;border-top:1px solid #eee;">
        <p style="color:#999;font-size:12px;">
          <a href="{url_baixa}" style="color:#999;">Donar-se de baixa del newsletter</a>
        </p>
      </div>
    </div>"""


def get_benvinguda_soci_html(soci, token_baixa):
    """Plantilla HTML de benvinguda per a nous socis."""
    url_baixa = url_for('public.soci_baixa', token=token_baixa, _external=True)
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">
      <div style="background:#d32f2f;color:white;padding:20px;text-align:center;">
        <h2>AMCTE - Associació Mima el Cor</h2>
        <p style="margin:0;font-size:14px;opacity:0.8;">Terres de l'Ebre</p>
      </div>
      <div style="padding:30px;">
        <h3>Benvingut/da, {soci.nom}!</h3>
        <p>El vostre registre com a soci ha estat completat correctament.</p>
        <table style="width:100%;border-collapse:collapse;margin:20px 0;">
          <tr><td style="padding:8px;color:#777;">NIF:</td><td style="padding:8px;"><b>{soci.nif}</b></td></tr>
          <tr><td style="padding:8px;color:#777;">Email:</td><td style="padding:8px;"><b>{soci.email}</b></td></tr>
          <tr><td style="padding:8px;color:#777;">Quota anual:</td><td style="padding:8px;"><b>{float(soci.quota_anual or 0):.2f} €</b></td></tr>
          <tr><td style="padding:8px;color:#777;">Data d'alta:</td><td style="padding:8px;"><b>{soci.data_alta}</b></td></tr>
        </table>
        <p>Gràcies pel vostre suport a la causa!</p>
        <hr style="margin:30px 0;border:none;border-top:1px solid #eee;">
        <p style="color:#999;font-size:12px;">
          Si desitgeu donar-vos de baixa com a socis:<br>
          <a href="{url_baixa}" style="color:#999;">Sol·licitar baixa de soci</a>
        </p>
      </div>
    </div>"""
