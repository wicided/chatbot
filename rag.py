"""RAG：从聊天记录中检索最相似的对话"""
import json
import difflib
from pathlib import Path

# 加载聊天记录
PAIRS_FILE = Path(__file__).parent / "chat_export" / "conversation_pairs.json"
conversation_pairs = []

if PAIRS_FILE.exists():
    with open(PAIRS_FILE, encoding="utf-8") as f:
        conversation_pairs = json.load(f)
    print(f"RAG: 加载了 {len(conversation_pairs)} 组对话对")
else:
    print("RAG: 未找到聊天记录文件")


def find_similar_pairs(query: str, top_n: int = 2) -> list:
    """找到最相似的 N 组对话"""
    if not conversation_pairs:
        return []

    scored = []
    for pair in conversation_pairs:
        # 用我和她的消息一起匹配
        text = (pair.get("me", "") + " " + pair.get("her", "")).strip()
        if not text:
            continue
        # 简单相似度计算
        score = difflib.SequenceMatcher(None, query, text).ratio()
        scored.append((score, pair))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [p for s, p in scored[:top_n] if s > 0.05]


def build_examples(query: str) -> str:
    """构建示例对话文本"""
    pairs = find_similar_pairs(query, top_n=5)
    if not pairs:
        return ""

    lines = ["\n【以下是你和女朋友的真实聊天示例，请参考你的说话风格回复】"]
    for p in pairs:
        me = p.get("me", "")
        her = p.get("her", "")
        if me and her:
            lines.append(f"  你: {me}")
            lines.append(f"  她: {her}")
    return "\n".join(lines)
