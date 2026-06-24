# WeChat AI Bot - 微信公众号 AI 机器人

基于 DeepSeek API 的微信公众号 AI 自动回复机器人，支持多人个性回复、长期记忆。

## 项目结构

```
├── mp_bot.py                # 主服务器（Flask 监听80端口）
├── contacts_config.py       # 联系人配置（openid→姓名映射）
├── rag.py                   # RAG 对话检索
├── memory_module.py         # 长期记忆模块
├── prompt.md                # 默认提示词
├── contacts/                # 联系人性格数据
│   ├── 佳怡宝贝/prompt/persona.md
│   └── 老哥/prompt/persona.md
├── requirements.txt         # 依赖
└── .env                     # API 密钥（不提交到 Git）
```

## 部署

```bash
# 1. 装环境
apt install -y python3 python3-pip python3-venv git

# 2. 克隆
git clone <仓库地址> /root/wechat-bot
cd /root/wechat-bot

# 3. 虚拟环境 + 依赖
python3 -m venv venv
venv/bin/pip3 install -r requirements.txt

# 4. 配 .env
cp .env.example .env
# 填入你的 DeepSeek API Key

# 5. 启动
nohup venv/bin/python3 mp_bot.py > bot.log 2>&1 &
```

## 公众号配置

设置与开发 -> 基本配置：
- URL: `http://你的服务器IP/`
- Token: `wechatAiBot2024`
- 明文模式

## 添加联系人

1. 新用户发消息后在日志中找到 openid
2. 在 `contacts_config.py` 的 CONTACTS 字典中添加
3. 在 `contacts/` 下创建文件夹，放入 `prompt/persona.md`
