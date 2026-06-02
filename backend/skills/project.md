# 项目文件结构

```
backend/
├── src/
│   ├── graph/
│   │   ├── chains/agent.py       # LLM 配置
│   │   ├── nodes/agentNode.py    # Agent 节点
│   │   ├── tools/                # 工具目录
│   │   └── state.py              # 状态定义
│   ├── config/                   # 配置
│   └── main.py                   # 入口
├── skills/                       # 技能文件（本目录）
└── .env                          # 环境变量
```

## 可用命令

- `fastapi dev src/main.py` - 启动开发服务器
- `uv sync` - 同步依赖
