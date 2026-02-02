# chat/views.py
import uuid as uuid_lib
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from characters.models import Character
from .models import ChatSession, ChatMessage
from .serializers import ChatMessageSerializer
# chat/views.py 顶部 import（去重）
from .prompting import build_prompt_messages, render_prompt_text, generate_reply_llm, generate_reply_mvp

from .llm import qwen_chat
from .memory import extract_and_update

from .renderers import UTF8JSONRenderer

def _load_recent_history(session: ChatSession, limit: int = 12):
    """
    从数据库取最近 N 条消息，按时间正序返回（user/assistant 交替）
    """
    qs = session.messages.all().order_by("-created_at", "-id")[:limit]
    rows = list(qs)[::-1]  # 反转成正序

    history = [{"role": m.role, "text": m.text} for m in rows]

    return history


class ChatView(APIView):
    renderer_classes = [UTF8JSONRenderer]
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(
            {
                "ok": True,
                "hint": "Use POST /api/chat/ with JSON: {character_id, text, session_id?}. Add ?debug=1 on POST to return debug_prompt.",
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        character_id = request.data.get("character_id")
        text = (request.data.get("text") or "").strip()
        session_id = request.data.get("session_id")  # 可选
        debug = (request.query_params.get("debug") == "1") or (request.data.get("debug") is True)

        if not character_id:
            return Response({"error": "character_id required"}, status=status.HTTP_400_BAD_REQUEST)
        if not text:
            return Response({"error": "text required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            character = Character.objects.get(id=character_id)
        except Character.DoesNotExist:
            return Response({"error": "character not found"}, status=status.HTTP_404_NOT_FOUND)

        # 1) 获取 / 创建 session
        session = None
        if session_id:
            try:
                sid = uuid_lib.UUID(str(session_id))
                session = ChatSession.objects.filter(id=sid).select_related("character").first()
            except Exception:
                session = None

        if session is None:
            session = ChatSession.objects.create(character=character)
        else:
            if session.character_id != character.id:
                return Response(
                    {"error": "session_id does not match character_id"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # 2) 写入 user 消息（先落库）
        ChatMessage.objects.create(session=session, role="user", text=text)

        # ✅ 2.5) 先抽取记忆并保存（关键：防止后面 prompt 用到的是旧/空 memory）
        new_mem, changed = extract_and_update(session.memory_json or {}, text)
        if changed:
            session.memory_json = new_mem
            session.save(update_fields=["memory_json"])

        # 3) 读取历史 + 拼接 messages
        history = _load_recent_history(session=session, limit=12)
        prompt_messages = build_prompt_messages(character, history, memory=session.memory_json or {})

        engine = "llm"
        llm_error = None

        try:
            assistant_text = generate_reply_llm(character, prompt_messages)  # 真 LLM
            if not assistant_text.strip():
                raise RuntimeError("LLM returned empty text")
        except Exception as e:
            engine = "mvp"
            llm_error = repr(e)
            assistant_text = generate_reply_mvp(character, prompt_messages, memory=session.memory_json or {})

        ChatMessage.objects.create(session=session, role="assistant", text=assistant_text)

        resp = {
            "session_id": str(session.id),
            "character_id": character.id,
            "assistant_text": assistant_text,
        }

        if debug:
            resp["debug_engine"] = engine
            if llm_error:
                resp["debug_llm_error"] = llm_error
            resp["debug_prompt"] = render_prompt_text(prompt_messages)

        return Response(resp, status=status.HTTP_200_OK)


class SessionMessagesView(APIView):
    renderer_classes = [UTF8JSONRenderer]
    authentication_classes = []
    permission_classes = []

    def get(self, request, session_id):
        session = ChatSession.objects.filter(id=session_id).select_related("character").first()
        if not session:
            return Response({"error": "session not found"}, status=status.HTTP_404_NOT_FOUND)

        qs = session.messages.all().order_by("created_at", "id")
        data = ChatMessageSerializer(qs, many=True).data

        return Response(
            {"session_id": str(session.id), "character_id": session.character_id, "messages": data},
            status=status.HTTP_200_OK,
        )
