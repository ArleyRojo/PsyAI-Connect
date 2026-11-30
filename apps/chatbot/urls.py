from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.chatbot.views import (
    ChatbotViewSet,
    ChatHistorialDeleteViewSet,
    PrediagnosticoChatbotViewSet,
)

app_name = "chatbot"

# Las rutas de encuesta, configuración, consentimiento, contactos y mensajes del chat
# las atiende apps/patients/urls.py, que se incluye antes en config/urls.py.
# Aquí estaban repetidas y Django nunca llegaba a ellas.
router = DefaultRouter()
router.register(r"chatbot/prediagnostico", PrediagnosticoChatbotViewSet, basename="chatbot-prediagnostico")
router.register(r"chatbot", ChatbotViewSet, basename="chatbot")
router.register(r"chat/historial", ChatHistorialDeleteViewSet, basename="chat-historial-delete")

urlpatterns = [
    path("", include(router.urls)),
]
