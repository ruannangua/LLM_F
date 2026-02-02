from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.http import HttpResponse

def index(request):
    return HttpResponse("Backend is running ✅")

class HealthView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response({"ok": True}, status=status.HTTP_200_OK)

class EchoView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        text = (request.data.get("text") or "").strip()
        if not text:
            return Response({"error": "empty text"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"assistant_text": f"收到：{text}"}, status=status.HTTP_200_OK)
