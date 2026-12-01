"""Correo por la API HTTP de Brevo (Render gratis bloquea los puertos SMTP)."""
from unittest.mock import MagicMock, patch

import pytest
from django.core.mail import EmailMultiAlternatives, get_connection, send_mail

from apps.core.email_backends import BREVO_URL, BrevoEmailBackend

BACKEND = "apps.core.email_backends.BrevoEmailBackend"


def _ok():
    return MagicMock(status_code=201, text='{"messageId":"x"}')


@pytest.fixture
def brevo(settings):
    settings.EMAIL_BACKEND = BACKEND
    settings.BREVO_API_KEY = "clave-de-prueba"
    settings.DEFAULT_FROM_EMAIL = "PsyAI Connect <psyai@gmail.com>"
    return settings


def test_envia_html_y_texto_por_https(brevo):
    with patch("apps.core.email_backends.requests.post", return_value=_ok()) as post:
        msg = EmailMultiAlternatives("Asunto", "texto plano", to=["Ana <ana@test.com>"])
        msg.attach_alternative("<p>hola</p>", "text/html")
        assert msg.send() == 1

    url = post.call_args.args[0]
    datos = post.call_args.kwargs["json"]
    assert url == BREVO_URL == "https://api.brevo.com/v3/smtp/email"
    assert post.call_args.kwargs["headers"]["api-key"] == "clave-de-prueba"
    assert datos["sender"] == {"email": "psyai@gmail.com", "name": "PsyAI Connect"}
    assert datos["to"] == [{"email": "ana@test.com", "name": "Ana"}]
    assert datos["subject"] == "Asunto"
    assert datos["htmlContent"] == "<p>hola</p>"
    assert datos["textContent"] == "texto plano"


def test_send_mail_simple_y_adjuntos(brevo):
    with patch("apps.core.email_backends.requests.post", return_value=_ok()) as post:
        assert send_mail("Hola", "cuerpo", None, ["a@test.com"]) == 1
        msg = EmailMultiAlternatives("Factura", "ver adjunto", to=["b@test.com"], bcc=["c@test.com"])
        msg.attach("factura.txt", "contenido", "text/plain")
        msg.send()

    primero = post.call_args_list[0].kwargs["json"]
    assert primero["sender"]["email"] == "psyai@gmail.com"
    segundo = post.call_args_list[1].kwargs["json"]
    assert segundo["bcc"] == [{"email": "c@test.com"}]
    assert segundo["attachment"][0]["name"] == "factura.txt"


def test_error_de_brevo_lanza_excepcion_y_se_puede_silenciar(brevo):
    malo = MagicMock(status_code=401, text="unauthorized")
    with patch("apps.core.email_backends.requests.post", return_value=malo):
        with pytest.raises(RuntimeError):
            EmailMultiAlternatives("x", "y", to=["a@test.com"]).send()
        conn = get_connection(BACKEND, fail_silently=True)
        assert conn.send_messages([EmailMultiAlternatives("x", "y", to=["a@test.com"])]) == 0


def test_recuperacion_usa_brevo(brevo):
    """El correo de recuperación de contraseña sale por Brevo cuando hay clave."""
    from apps.authentication.services import MailService

    with patch("apps.core.email_backends.requests.post", return_value=_ok()) as post:
        assert MailService.send_recovery_email("u@test.com", "https://x.onrender.com/reset-password.html?token=t") is True
    datos = post.call_args.kwargs["json"]
    assert datos["to"] == [{"email": "u@test.com"}]
    assert "token=t" in datos["htmlContent"]


def test_settings_activan_brevo_solo_con_clave(monkeypatch):
    """Sin BREVO_API_KEY el backend sigue siendo SMTP; con la clave pasa a Brevo."""
    import importlib

    import config.settings.base as base

    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    monkeypatch.setenv("EMAIL_HOST_USER", "x@gmail.com")
    sin = importlib.reload(base)
    assert sin.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend"

    monkeypatch.setenv("BREVO_API_KEY", "abc")
    con = importlib.reload(base)
    assert con.EMAIL_BACKEND == BACKEND

    monkeypatch.delenv("BREVO_API_KEY")
    monkeypatch.delenv("EMAIL_HOST_USER")
    importlib.reload(base)


def test_backend_directo_sin_destinatarios_no_envia():
    with patch("apps.core.email_backends.requests.post") as post:
        assert BrevoEmailBackend(api_key="k").send_messages([EmailMultiAlternatives("x", "y", to=[])]) == 0
    post.assert_not_called()
