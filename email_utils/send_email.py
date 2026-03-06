from flask_mail import Mail, Message
from flask import current_app

mail = None

def init_mail(app):
    global mail
    mail = Mail(app)
    mail.init_app(app)

def send_email(to_email, subject, html_body=None, text_body=None):
    if mail is None:
        raise RuntimeError("Mail instance not initialized. Call init_mail(app) first.")

    msg = Message(
        subject=subject,
        sender=current_app.config.get('MAIL_USERNAME'),
        recipients=[to_email]
    )
    if text_body:
        msg.body = text_body
    if html_body:
        msg.html = html_body

    mail.send(msg)
