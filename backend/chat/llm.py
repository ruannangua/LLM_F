import os
from typing import Any, Dict, List

from openai import OpenAI

import os
from openai import OpenAI

def call_llm(instructions: str, messages: list[dict], temperature: float = 0.7) -> str:
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing DASHSCOPE_API_KEY env var")

    base_url = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    model = os.getenv("QWEN_MODEL", "qwen-plus")

    client = OpenAI(api_key=api_key, base_url=base_url)

    full_messages = [{"role": "system", "content": instructions}] + [
        {"role": m["role"], "content": m.get("content", "")} for m in messages
    ]

    resp = client.chat.completions.create(
        model=model,
        messages=full_messages,
        temperature=temperature,
    )
    return (resp.choices[0].message.content or "").strip()
def _normalize_messages(prompt_messages: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """
    兼容你现在的 prompting 层输出：
    - 标准 OpenAI 格式: {"role": "...", "content": "..."}
    - 你历史结构: {"role": "...", "text": "..."}
    """
    out = []
    for m in prompt_messages:
        role = m.get("role")
        content = m.get("content", None)
        if content is None:
            content = m.get("text", "")
        out.append({"role": role, "content": str(content)})
    return out


def qwen_chat(prompt_messages: List[Dict[str, Any]]) -> str:
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing DASHSCOPE_API_KEY env var")

    base_url = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    model = os.getenv("QWEN_MODEL", "qwen-plus")

    client = OpenAI(api_key=api_key, base_url=base_url)

    messages = _normalize_messages(prompt_messages)

    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.7,
    )

    # OpenAI SDK 返回结构：choices[0].message.content
    return (resp.choices[0].message.content or "").strip()
