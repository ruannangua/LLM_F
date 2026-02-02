from django.urls import path
from .views import ChatView, SessionMessagesView

urlpatterns = [
    path("", ChatView.as_view()),  # POST /api/chat/
    path("sessions/<uuid:session_id>/messages/", SessionMessagesView.as_view()),  # GET /api/chat/sessions/<id>/messages/
]
