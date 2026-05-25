from flask import Blueprint, render_template, request, redirect, url_for, flash
from utils.extensions import mail
from utils.email import send_email, get_benvinguda_newsletter_html
from dao import subscriptor_dao

bp = Blueprint('newsletter', __name__, url_prefix='/newsletter')


@bp.route('/', methods=['POST'])
def subscribe():
    email = request.form.get('email', '').strip()
    if not email:
        flash('Has d\'introduir un email vàlid.', 'error')
        return redirect(request.referrer or url_for('public.index'))

    existing = subscriptor_dao.by_email(email)
    if existing:
        flash('Aquest email ja estava subscrit al newsletter.', 'error')
    else:
        sub = subscriptor_dao.create_with_token(email)

        html = get_benvinguda_newsletter_html(sub.token)
        send_email(mail, 'Subscripció al newsletter confirmada', [email], html)

        flash('Gràcies! T\'has subscrit al newsletter correctament.', 'success')

    return redirect(request.referrer or url_for('public.index'))


@bp.route('/baixa/<token>')
def baixa(token):
    sub = subscriptor_dao.get(token)
    if not sub:
        flash('L\'enllaç de baixa no és vàlid o ja has estat donat de baixa.', 'error')
        return redirect(url_for('public.index'))
    return render_template('newsletter_baixa_confirm.html', token=token)


@bp.route('/baixa/<token>/confirmat')
def baixa_confirmat(token):
    sub = subscriptor_dao.get(token)
    if sub:
        email = sub.email
        subscriptor_dao.delete(sub)
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;">
          <div style="background:#212121;color:white;padding:20px;text-align:center;">
            <h2>AMCTE - Associació Mima el Cor</h2>
            <p style="margin:0;font-size:14px;opacity:0.8;">Terres de l'Ebre</p>
          </div>
          <div style="padding:30px;">
            <p>Heu estat donat/da de baixa del newsletter correctament.</p>
            <p style="color:#777;">Ja no rebreu notificacions de noves notícies.
               Si en algun moment voleu tornar a subscriure-us, podeu fer-ho des del web.</p>
          </div>
        </div>"""
        send_email(mail, 'Baixa del newsletter confirmada', [email], html)
        flash('Has estat donat/da de baixa del newsletter. T\'hem enviat un email de confirmació.', 'success')
    else:
        flash('L\'enllaç de baixa no és vàlid o ja has estat donat de baixa.', 'error')
    return redirect(url_for('public.index'))
