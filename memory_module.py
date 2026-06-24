"""
长期记忆模块（轻量版，无额外依赖）
用 JSON 文件存储 + 关键词匹配检索
"""
import json
import logging
import re
from pathlib import Path
from datetime import datetime

import os

logger = logging.getLogger("wechat_mp_bot")

MEMORY_DIR = Path(__file__).parent / "long_term_memory"
MEMORY_DIR.mkdir(exist_ok=True)


def extract_and_store(openid: str, contact_name: str, user_msg: str, ai_reply: str):
    """从对话中提取关键信息并存储"""
    filepath = MEMORY_DIR / f"{openid}.json"

    existing_facts = set()
    if filepath.exists():
        with open(filepath, encoding="utf-8") as f:
            for m in json.load(f):
                existing_facts.add(m["fact"])

    from openai import OpenAI
    client = OpenAI(
        api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
        base_url="https://api.deepseek.com/v1"
    )

    prompt = f"""从以下对话中提取关于"{contact_name}"的重要信息，只提取事实性的内容。
以JSON数组格式返回，每项: {{"fact": "事实", "category": "偏好|习惯|日期|性格|其他"}}
没有就返回[]

对话：
{contact_name}: {user_msg}
你: {ai_reply}"""

    try:
        resp = client.chat.completions.create(
            model="deepseek-v4-flash",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=1000
        )
        result = resp.choices[0].message.content.strip()
        json_match = re.search(r'\[.*?\]', result, re.DOTALL)
        if not json_match:
            return []

        new_facts = json.loads(json_match.group())
        if not new_facts:
            return []

        all_memories = []
        if filepath.exists():
            with open(filepath, encoding="utf-8") as f:
                all_memories = json.load(f)

        added = []
        for fact in new_facts:
            if fact["fact"] not in existing_facts:
                existing_facts.add(fact["fact"])
                fact["time"] = datetime.now().isoformat()
                all_memories.append(fact)
                added.append(fact)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(all_memories, f, ensure_ascii=False, indent=2)

        if added:
            logger.info(f"  记忆: 提取了 {len(added)} 条新信息")
            for f in added:
                logger.info(f"    [{f['category']}] {f['fact']}")

        return added
    except Exception as e:
        logger.error(f"  记忆提取失败: {e}")
        return []


def get_relevant_memories(openid: str, query: str, max_count: int = 5) -> str:
    """获取相关的长期记忆（关键词匹配）"""
    filepath = MEMORY_DIR / f"{openid}.json"
    if not filepath.exists():
        return ""

    with open(filepath, encoding="utf-8") as f:
        memories = json.load(f)

    if not memories:
        return ""

    # 关键词评分
    query_words = [w for w in re.findall(r'[\w一-鿿]+', query.lower()) if len(w) > 1]
    scored = []
    for m in memories:
        fact_text = m["fact"].lower()
        score = sum(2 for w in query_words if w in fact_text)
        # 分类匹配加分
        cat = m.get("category", "")
        if any(w in cat for w in query_words):
            score += 1
        scored.append((score, m))

    scored.sort(key=lambda x: -x[0])
    relevant = [s[1] for s in scored[:max_count] if s[0] > 0]

    if not relevant:
        return ""

    lines = ["\n【我记得这些相关的事】"]
    for m in relevant:
        lines.append(f"- {m['fact']}")
    return "\n".join(lines)
