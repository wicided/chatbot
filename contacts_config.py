"""
联系人配置管理
每个 openid 对应一个联系人，自动加载对应的 persona 和 style
"""
from pathlib import Path

BASE = Path(__file__).parent / "contacts"

# openid -> 联系人映射
# 新联系人首次发消息时会在日志里打印 openid，加到下面即可
CONTACTS = {
    "oeqnH2LsZLRkMix3KvEXn-JAF_Mc": {
        "name": "佳怡宝贝",
        "folder": "佳怡宝贝",
    },
    "oeqnH2FrlenXgGGQdYTosmC99DS8": {
        "name": "老哥",
        "folder": "老哥",
    },
    "oeqnH2JYkxHVxdfpAF3Izx-oc4Co": {
        "name": "佳怡宝贝",
        "folder": "佳怡宝贝",
    },
}


def get_contact(openid):
    """根据 openid 获取联系人信息"""
    return CONTACTS.get(openid)


def load_persona(openid):
    """加载联系人的性格说明书"""
    contact = get_contact(openid)
    if not contact:
        return ""

    persona_file = BASE / contact["folder"] / "prompt" / "persona.md"
    if persona_file.exists():
        with open(persona_file, encoding="utf-8") as f:
            return f.read().strip()
    return ""


def load_style(openid):
    """加载联系人的风格分析"""
    contact = get_contact(openid)
    if not contact:
        return ""

    style_file = BASE / contact["folder"] / "prompt" / "style.md"
    if style_file.exists():
        with open(style_file, encoding="utf-8") as f:
            return f.read().strip()
    return ""


def build_system_prompt(openid, default_prompt):
    """构建完整的 system prompt"""
    contact = get_contact(openid)
    if not contact:
        return default_prompt

    persona = load_persona(openid)
    if not persona:
        return default_prompt

    from datetime import datetime
    now = datetime.now()
    time_str = now.strftime("%Y年%m月%d日 %A %H:%M")

    return f"""当前时间：{time_str}

你现在的身份是我（Qh），在微信上和{contact['name']}聊天。

以下是你的性格说明书，请严格按照这个风格回复：

{persona}

## 回复格式要求
- 不要加括号动作描写（如"（笑）""（叹气）"），直接说话
- 直接回复对话内容，就像真人发微信一样
- 可以用[破涕为笑][捂脸]等表情

记住：你是Qh，不是AI助手，不要用AI的语气说话。"""
