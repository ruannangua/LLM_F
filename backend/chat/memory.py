# chat/memory.py
import re
from typing import Dict, Tuple, Any

# 一些常见疑问词/语气词：用来判断“不是事实陈述”
import re
from typing import Dict, Tuple, Any

QUESTION_PAT = re.compile(r"[?？]|(吗|么)$|(什么|啥|哪儿|哪里|哪个|几|是否|怎么|为什么)")
BAD_VALUE_PAT = re.compile(r"^(什么|啥|哪里|哪儿|哪个|不清楚|不知道|随便)$")

def _split_sentences(text: str):
    # 粗暴但好用：按常见分隔符切句
    parts = re.split(r"[。！？!?;\n\r]+", text)
    return [p.strip() for p in parts if p.strip()]

def _is_question(sent: str) -> bool:
    return bool(QUESTION_PAT.search(sent))

def _clean_value(v: str) -> str:
    v = v.strip()
    v = re.sub(r"[，,。.!！?？；;：:\(\)（）\"“”']", "", v)
    return v.strip()

def _valid_value(v: str) -> bool:
    if not v:
        return False
    if len(v) > 20:  # 你也可以调
        return False
    if BAD_VALUE_PAT.match(v):
        return False
    if QUESTION_PAT.search(v):  # “哪个城市/什么”这种直接干掉
        return False
    return True

def extract_and_update(memory: Dict[str, Any], user_text: str) -> Tuple[Dict[str, Any], bool]:
    mem = dict(memory or {})
    changed = False

    # 句子级抽取：只抽“声明句”，跳过问句
    for sent in _split_sentences(user_text):
        if _is_question(sent):
            continue

        # 我叫X / 我是X
        m = re.search(r"(?:我叫|我是)\s*([^\s，,。.!！?？；;：:\(\)（）\"“”']+)", sent)
        if m:
            name = _clean_value(m.group(1))
            if _valid_value(name) and mem.get("user_name") != name:
                mem["user_name"] = name
                changed = True

        # 我在Y / 我住在Y / 我来自Y
        m = re.search(r"(?:我在|我住在|我来自)\s*([^\s，,。.!！?？；;：:\(\)（）\"“”']+)", sent)
        if m:
            city = _clean_value(m.group(1))
            if _valid_value(city) and mem.get("user_city") != city:
                mem["user_city"] = city
                changed = True

        # 我喜欢Z / 我爱Z
        m = re.search(r"(?:我喜欢|我爱)\s*([^\s，,。.!！?？；;：:\(\)（）\"“”']+)", sent)
        if m:
            like = _clean_value(m.group(1))
            if _valid_value(like) and mem.get("user_likes") != like:
                mem["user_likes"] = like
                changed = True

    return mem, changed
