from django.db import models
from django.conf import settings


class Character(models.Model):
    VISIBILITY_CHOICES = [
        ("private", "private"),
        ("unlisted", "unlisted"),
        ("public", "public"),
    ]
    VOICE_PROVIDER_CHOICES = [
        ("openai", "openai"),
        ("elevenlabs", "elevenlabs"),
        ("none", "none"),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="characters",
        null=True,
        blank=True,  # MVP 先允许空，后面接登录再强制
    )

    name = models.CharField(max_length=64)
    bio = models.TextField(blank=True, default="")                 # 简介
    system_prompt = models.TextField(default="")                   # 人设/性格（system）
    personality_json = models.JSONField(default=dict, blank=True)  # 额外性格参数

    voice_provider = models.CharField(
        max_length=16, choices=VOICE_PROVIDER_CHOICES, default="openai"
    )
    voice_id = models.CharField(max_length=128, blank=True, default="")  # openai voice / elevenlabs voice_id

    visibility = models.CharField(
        max_length=16, choices=VISIBILITY_CHOICES, default="private"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name
