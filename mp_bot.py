"""
微信公众号 AI 机器人 - 同步回复版
个人订阅号只能用同步回复（5秒内返回）
"""
import os, json, time, hashlib, logging, threading
from datetime import datetime
from pathlib import Path
from flask import Flask, request
from openai import OpenAI

WECHAT_TOKEN = os.environ.get("WECHAT_TOKEN", "wechatAiBot2024")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_API_BASE = os.environ.get("DEEPSEEK_API_BASE", "https://api.deepseek.com/v1")
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-flash")

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / f"mp_bot_{datetime.now():%Y%m%d}.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("wechat_mp_bot")

HISTORY_DIR = Path(__file__).parent / "history_mp"

def load_history(openid: str, max_items: int = 2) -> list:
    filepath = HISTORY_DIR / f"{openid}.json"
    if filepath.exists() and filepath.stat().st_size > 0:
        try:
            with open(filepath, encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and len(data) > 0:
                    return data[-max_items:]
        except (json.JSONDecodeError, Exception):
            logger.warning(f"历史文件损坏，重新创建: {filepath.name}")
            filepath.unlink(missing_ok=True)
    return []

def save_history(openid: str, role: str, content: str):
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    filepath = HISTORY_DIR / f"{openid}.json"
    history = []
    if filepath.exists():
        with open(filepath, encoding="utf-8") as f:
            history = json.load(f)
    history.append({"role": role, "content": content, "time": datetime.now().isoformat()})
    if len(history) > 100: history = history[-100:]
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

PROCESSED_MSG_IDS = set()
PROMPT_FILE = Path(__file__).parent / "prompt.md"

# 联系人配置（从 contacts_config.py 加载）
try:
    from contacts_config import CONTACTS, build_system_prompt as contact_build_prompt
    CONTACT_NAMES = {v["name"] for v in CONTACTS.values()}
except ImportError:
    CONTACTS = {}
    CONTACT_NAMES = set()
    def contact_build_prompt(openid, default): return default

def load_system_prompt() -> str:
    if PROMPT_FILE.exists():
        with open(PROMPT_FILE, encoding="utf-8") as f:
            content = f.read().strip()
        return content or "你是一个友好的微信聊天助手。"
    return "你是一个友好的微信聊天助手。"

DEFAULT_PROMPT = load_system_prompt()

def handle_text_message(openid: str, content: str, msg_id: str = "") -> str:
    """同步处理消息（必须在5秒内返回）"""
    if msg_id:
        if msg_id in PROCESSED_MSG_IDS:
            return ""
        PROCESSED_MSG_IDS.add(msg_id)
        if len(PROCESSED_MSG_IDS) > 1000: PROCESSED_MSG_IDS.clear()

    logger.info(f"📩 [{openid}]: {content[:60]}")

    # 保存用户消息
    save_history(openid, "user", content)

    start = time.time()
    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_API_BASE)
    history = load_history(openid, max_items=16)

    # 根据联系人加载对应的 prompt（性格说明书）
    system_content = contact_build_prompt(openid, DEFAULT_PROMPT)

    # RAG：对有性格说明书的联系人，加相似对话示例
    try:
        from rag import build_examples
        examples = build_examples(content)
        if examples:
            system_content += examples
    except ImportError:
        pass

    # 长期记忆：提取相关的重要信息
    try:
        from memory_module import get_relevant_memories
        memories = get_relevant_memories(openid, content)
        if memories:
            system_content += memories
    except ImportError:
        pass

    messages = [{"role": "system", "content": system_content}]
    for h in history[:-1]:  # 只取前1条历史，当前消息已在history里
        messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": content})

    try:
        resp = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=messages,
            temperature=0.5,
            max_tokens=150,  # 更短，加快速度
            extra_body={"thinking": {"type": "disabled"}} if "deepseek" in DEEPSEEK_MODEL else {},
        )
        reply = resp.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"AI调用失败: {e}")
        reply = "抱歉，我卡了一下，再试试？😅"

    elapsed = time.time() - start
    logger.info(f"  → AI ({elapsed:.1f}s): {reply[:40]}...")

    save_history(openid, "assistant", reply)

    # 长期记忆：后台提取重要信息
    try:
        contact_name = "朋友"
        from contacts_config import get_contact
        c = get_contact(openid)
        if c:
            contact_name = c["name"]
        from memory_module import extract_and_store
        extract_and_store(openid, contact_name, content, reply)
    except Exception:
        pass

    return reply

def verify_signature(timestamp, nonce, signature):
    tmp = "".join(sorted([WECHAT_TOKEN, timestamp, nonce]))
    return hashlib.sha1(tmp.encode()).hexdigest() == signature

def parse_message(xml_data):
    import xml.etree.ElementTree as ET
    return {child.tag: child.text for child in ET.fromstring(xml_data)}

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def wechat():
    if request.method == "GET":
        if verify_signature(
            request.args.get("timestamp",""),
            request.args.get("nonce",""),
            request.args.get("signature","")
        ):
            return request.args.get("echostr", "")
        return "fail"

    xml_data = request.data.decode("utf-8")
    msg = parse_message(xml_data)
    msg_type = msg.get("MsgType", "")
    from_user = msg.get("FromUserName", "")
    content = msg.get("Content", "")
    msg_id = msg.get("MsgId", "")

    if msg_type == "text" and content.strip():
        reply = handle_text_message(from_user, content.strip(), msg_id)
        if reply:
            xml = f"""<xml>
<ToUserName><![CDATA[{from_user}]]></ToUserName>
<FromUserName><![CDATA[{msg.get('ToUserName','')}]]></FromUserName>
<CreateTime>{int(time.time())}</CreateTime>
<MsgType><![CDATA[text]]></MsgType>
<Content><![CDATA[{reply}]]></Content>
</xml>"""
            return xml, 200, {"Content-Type": "application/xml"}
    elif msg_type == "event" and msg.get("Event") == "subscribe":
        reply = "欢迎关注！有什么问题尽管问我 😊"
        xml = f"""<xml>
<ToUserName><![CDATA[{from_user}]]></ToUserName>
<FromUserName><![CDATA[{msg.get('ToUserName','')}]]></FromUserName>
<CreateTime>{int(time.time())}</CreateTime>
<MsgType><![CDATA[text]]></MsgType>
<Content><![CDATA[{reply}]]></Content>
</xml>"""
        return xml, 200, {"Content-Type": "application/xml"}
    return "success"

@app.route("/health")
def health():
    return "ok"

if __name__ == "__main__":
    logger.info("启动服务器...")
    # 直接监听80端口，不需要 Nginx
    app.run(host="0.0.0.0", port=80, debug=False)
