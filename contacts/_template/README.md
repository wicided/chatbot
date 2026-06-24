# 联系人数据管理

每个联系人一个文件夹，结构如下：

```
contacts/
├── 联系人名字/
│   ├── raw/          ← 原始导出聊天记录 (JSON/TXT)
│   │   └── chat.json
│   ├── prompt/       ← AI 分析后提炼的角色 prompt
│   │   ├── style.md        — 说话风格描述
│   │   └── persona.md      — 角色人设（对方是谁、该怎么称呼等）
│   ├── vectors/      ← 向量数据库文件（RAG 检索）
│   │   └── index/
│   └── examples/     ← 精选对话示例（人工筛选优质样本）
│       └── pairs.json
```

## 使用流程

1. 导出聊天记录 → 放入 `raw/chat.json`
2. 运行分析脚本 → 生成 `prompt/style.md`
3. 人工补充 → 修改 `prompt/persona.md`
4. 系统自动加载 → 回复时参考这些数据
