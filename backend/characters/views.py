from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from .models import Character
from .serializers import CharacterSerializer


class CharacterViewSet(viewsets.ModelViewSet):
    """
    MVP：先不做登录权限，AllowAny
    后面接 JWT 后，再改成只允许 owner 操作 + public/unlisted 访问控制
    """
    permission_classes = [AllowAny]
    queryset = Character.objects.all().order_by("-updated_at")
    serializer_class = CharacterSerializer
