from rest_framework import serializers
from .models import Character


class CharacterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Character
        fields = [
            "id",
            "name",
            "bio",
            "system_prompt",
            "personality_json",
            "voice_provider",
            "voice_id",
            "visibility",
            "created_at",
            "updated_at",
        ]
