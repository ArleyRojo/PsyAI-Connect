"""
Envío de correos por la API HTTP de Brevo.

Render (plan gratis) bloquea la salida por los puertos SMTP (25, 465 y 587), así que en
producción los correos no pueden salir por smtp.gmail.com. Este backend manda los mismos
correos de Django por HTTPS (puerto 443) a la API de Brevo.

Se activa solo si existe la variable BREVO_API_KEY (ver config/settings/base.py).
El remitente (DEFAULT_FROM_EMAIL) debe estar verificado como "sender" en Brevo.
"""
import base64
import logging
from email.utils import parseaddr

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def _persona(direccion):
    nombre, correo = parseaddr(direccion)
    datos = {"email": correo}
    if nombre:
        datos["name"] = nombre
    return datos


class BrevoEmailBackend(BaseEmailBackend):
    def __init__(self, fail_silently=False, api_key=None, timeout=None, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.api_key = api_key or getattr(settings, "BREVO_API_KEY", "")
        self.timeout = timeout or getattr(settings, "EMAIL_TIMEOUT", 10) or 10

    def send_messages(self, email_messages):
        if not email_messages:
            return 0
        enviados = 0
        for mensaje in email_messages:
            try:
                if self._enviar(mensaje):
                    enviados += 1
            except Exception:
                logger.exception("No se pudo enviar el correo por Brevo")
                if not self.fail_silently:
                    raise
        return enviados

    def _enviar(self, mensaje):
        destinatarios = mensaje.to or []
        if not (destinatarios or mensaje.cc or mensaje.bcc):
            return False

        datos = {
            "sender": _persona(mensaje.from_email or settings.DEFAULT_FROM_EMAIL),
            "subject": mensaje.subject,
        }
        if destinatarios:
            datos["to"] = [_persona(d) for d in destinatarios]
        else:
            # Brevo exige al menos un "to": si solo hay copias ocultas, el primero pasa a "to"
            datos["to"] = [_persona(mensaje.bcc[0])]
        if mensaje.cc:
            datos["cc"] = [_persona(d) for d in mensaje.cc]
        bcc = mensaje.bcc[1:] if not destinatarios else mensaje.bcc
        if bcc:
            datos["bcc"] = [_persona(d) for d in bcc]
        if mensaje.reply_to:
            datos["replyTo"] = _persona(mensaje.reply_to[0])

        html = None
        for contenido, tipo in getattr(mensaje, "alternatives", []) or []:
            if tipo == "text/html":
                html = contenido
        if getattr(mensaje, "content_subtype", "plain") == "html":
            html = mensaje.body
        elif mensaje.body:
            datos["textContent"] = mensaje.body
        if html:
            datos["htmlContent"] = html
        if not html and not mensaje.body:
            datos["textContent"] = " "

        adjuntos = []
        for adjunto in mensaje.attachments or []:
            if isinstance(adjunto, tuple) or hasattr(adjunto, "filename"):
                nombre, contenido = adjunto[0], adjunto[1]
                if isinstance(contenido, str):
                    contenido = contenido.encode("utf-8")
                adjuntos.append({"name": nombre or "adjunto", "content": base64.b64encode(contenido).decode("ascii")})
        if adjuntos:
            datos["attachment"] = adjuntos

        respuesta = requests.post(
            BREVO_URL,
            json=datos,
            headers={"api-key": self.api_key, "accept": "application/json"},
            timeout=self.timeout,
        )
        if respuesta.status_code >= 400:
            raise RuntimeError(f"Brevo respondió {respuesta.status_code}: {respuesta.text[:300]}")
        return True
