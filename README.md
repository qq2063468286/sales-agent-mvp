# 智能销售/线索转化 Agent MVP

## 快速启动

1. 安装依赖
```bash
pip install -r requirements.txt
```

2. 配置 API Key
```bash
cp .env.example .env
# 编辑 .env 填入你的 OpenAI API Key
```

3. 运行
```bash
python main.py
```

## 功能
- 线索资质智能打分
- 企业背景研究
- 个性化销售邮件生成
- CRM 保存 + 邮件发送模拟
- LangGraph 多 Agent 工作流

后续可轻松扩展为 Web 服务、企业微信集成等。
