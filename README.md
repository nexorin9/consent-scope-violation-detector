# 知情同意书合规范围实时比对与矛盾检测系统

## 项目概述

**consent-scope-violation-detector** 是一款用于检测医院知情同意书合规范围的工具系统。该系统将同意书文本解析为结构化规则（允许操作×范围），与HIS医嘱实时对比，检测超出授权范围的操作，输出矛盾清单供医务科参考。

## 核心功能

- **同意书解析引擎**：将自然语言同意书条款解析为结构化规则
- **规则引擎**：检测超范围操作、过期操作、途径/剂量违规等矛盾
- **矛盾报告生成器**：生成违规汇总统计、整改建议
- **多格式输出**：支持 JSON、CSV、HTML 可视化报告

## 技术栈

- **核心引擎**：Python（数据适配层 + 同意书解析 + 规则引擎 + 报告生成）
- **CLI/可视化**：TypeScript/Node.js（CLI 包装 + HTML 报告）

## 目录结构

```
consent-scope-violation-detector/
├── src/                    # Python 源代码
│   ├── data_adapter.py     # 数据适配层
│   ├── consent_parser.py    # 同意书解析引擎
│   ├── rules_engine.py      # 规则引擎
│   ├── report_generator.py  # 报告生成器
│   └── main.py             # CLI 入口
├── src-ts/                 # TypeScript/Node.js CLI
├── templates/              # HTML 报告模板
├── data/                   # 示例数据
├── config/                 # 配置文件
├── docs/                   # 文档
├── README.md               # 中文说明（本文件）
├── README_EN.md            # 英文说明（Phase 6 生成）
├── requirements.txt        # Python 依赖
└── package.json            # Node.js 依赖
```

## 安装

### Python 依赖

```bash
pip install -r requirements.txt
```

### Node.js 依赖

```bash
cd src-ts
npm install
npm run build
```

## 使用方法

### 基本用法

```bash
# 使用 Python CLI
python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --output report.json

# 使用 Node.js CLI
node dist/index.js detect --consent data/sample_consent_forms.json --orders data/sample_orders.json
```

### 生成 HTML 报告

```bash
node dist/index.js report --input report.json --output report.html
```

### 查看帮助

```bash
python -m src.main --help
node dist/index.js --help
```

## 输出说明

检测结果包含：

- **违规汇总**：总违规数、高危数、涉及科室数
- **违规清单**：按患者/科室/严重程度分类
- **整改建议**：规则化整改建议

## 适用场景

- 医务科日常合规检查
- 等级评审准备自查
- 医疗质量持续改进

## 文档

详细文档位于 `docs/` 目录：

| 文档 | 说明 |
|------|------|
| [用户手册](docs/user-guide.md) | 完整安装、使用、配置指南 |
| [数据字段说明](docs/data-dictionary.md) | 数据结构详细定义 |
| [API 参考](docs/api-reference.md) | Python/TypeScript API 接口文档 |
| [配置说明](../config/README.md) | YAML 配置文件详解 |

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
