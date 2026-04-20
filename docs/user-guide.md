# 用户使用手册

本文档为知情同意书合规检测系统提供完整的安装、配置和使用指南。

## 目录

- [快速开始](#快速开始)
- [安装指南](#安装指南)
- [使用示例](#使用示例)
- [输出报告解读](#输出报告解读)
- [配置说明](#配置说明)
- [常见问题](#常见问题)

---

## 快速开始

### 5分钟快速上手

```bash
# 1. 克隆/下载项目
git clone <repository-url>
cd consent-scope-violation-detector

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3. 安装 Node.js 依赖
cd src-ts
npm install
npm run build
cd ..

# 4. 使用示例数据运行检测
node src-ts/dist/index.js detect --consent data/sample_consent_forms.json --orders data/sample_orders.json --output report.html
```

---

## 安装指南

### 环境要求

- **Python**: 3.8+
- **Node.js**: 16+
- **npm**: 8+

### Python 依赖安装

```bash
# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
.\venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

### Node.js 依赖安装

```bash
cd src-ts
npm install
npm run build
```

---

## 使用示例

### 基本检测命令

```bash
# 使用 Python CLI
python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --output report.json

# 使用 Node.js CLI
node src-ts/dist/index.js detect --consent data/sample_consent_forms.json --orders data/sample_orders.json --output report.html
```

### 生成不同格式的报告

```bash
# HTML 报告（推荐，可视化展示）
node src-ts/dist/index.js detect --consent data/sample_consent_forms.json --orders data/sample_orders.json --format html --output report.html

# JSON 报告（便于程序处理）
node src-ts/dist/index.js detect --consent data/sample_consent_forms.json --orders data/sample_orders.json --format json --output report.json

# CSV 报告（便于数据分析）
node src-ts/dist/index.js detect --consent data/sample_consent_forms.json --orders data/sample_orders.json --format csv --output report.csv
```

### 使用自定义配置

```bash
# 指定配置文件
node src-ts/dist/index.js detect --consent data/sample_consent_forms.json --orders data/sample_orders.json --config config/example.yaml --output report.html
```

### 查看帮助

```bash
# 查看 CLI 帮助
node src-ts/dist/index.js --help

# 查看检测命令帮助
node src-ts/dist/index.js detect --help
```

### 启动预览服务器

```bash
# 启动 HTTP 服务器预览 HTML 报告
node src-ts/dist/index.js serve --port 8080
```

### 数据验证

```bash
# 验证同意书数据格式
node src-ts/dist/index.js validate --type consent --file data/sample_consent_forms.json

# 验证医嘱数据格式
node src-ts/dist/index.js validate --type orders --file data/sample_orders.json
```

---

## 输出报告解读

### HTML 报告结构

HTML 报告包含以下部分：

#### 1. 汇总卡片

展示检测总体情况：

| 指标 | 说明 |
|------|------|
| 总违规数 | 检测到的违规总数量 |
| 高危数 | 严重程度为「高」的违规数量，需立即处理 |
| 涉及科室 | 违规涉及的科室数量 |
| 涉及患者 | 违规涉及的患者数量 |

#### 2. 科室分布图

柱状图展示各科室的违规数量分布，帮助定位问题高发科室。

#### 3. 违规类型分布

饼图展示各类违规类型的占比：

| 类型 | 说明 |
|------|------|
| scope_violation | 操作范围违规 |
| time_window_violation | 时间窗口违规 |
| route_violation | 给药途径违规 |
| dosage_violation | 剂量违规 |
| multi_consent_conflict | 多份同意书矛盾 |

#### 4. 时间线视图

按时间顺序展示违规发生的时间序列，便于追溯。

#### 5. 违规详情表格

包含以下列：

| 列名 | 说明 |
|------|------|
| 患者 | 患者姓名 |
| 科室 | 违规医嘱所属科室 |
| 违规类型 | 违规类型 |
| 严重程度 | 高/中/低/提示 |
| 描述 | 违规简要描述 |
| 建议 | 整改建议 |

支持排序和筛选功能。

#### 6. 整改建议

针对每类违规提供规则化的整改建议，便于医务科跟进处理。

### JSON 报告结构

```json
{
  "result_id": "DET-20260420-001",
  "detection_time": "2026-04-20T15:30:00Z",
  "summary": {
    "total_violations": 5,
    "high_severity_count": 2,
    "medium_severity_count": 2,
    "low_severity_count": 1
  },
  "violations": [...]
}
```

---

## 配置说明

### 配置文件位置

- **默认配置**: `config/default.yaml`
- **示例配置**: `config/example.yaml`

### 主要配置项

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| rules | 启用的检测规则 | 见 default.yaml |
| severityThresholds | 严重程度阈值 | high≥80, medium≥50, low≥20 |
| output.type | 输出格式 | html |
| output.path | 输出目录 | ./output |
| pythonEngine.path | Python 引擎路径 | ../src |
| pythonEngine.timeout | 执行超时(毫秒) | 30000 |

### 自定义配置示例

创建 `config/custom.yaml`:

```yaml
version: "1.0.0"

rules:
  - id: dosage_violation
    enabled: false  # 禁用剂量检测

severityThresholds:
  high: 90  # 提高高危阈值
  medium: 60
  low: 30

output:
  type: json
  path: ./my-output
```

---

## 常见问题

### Q: 检测结果为空是正常的吗？

A: 如果示例数据运行后没有违规记录，说明示例数据中没有设计违规场景。这是正常的，实际使用时根据真实数据产生违规记录。

### Q: 如何处理大量数据？

A: 对于大数据集（100+患者、1000+医嘱），建议：

1. 使用批处理模式分批检测
2. 调整 `performance.maxConcurrent` 配置增加并发
3. 启用缓存 `performance.cacheEnabled: true`

### Q: Python 引擎调用失败怎么办？

A: 检查以下内容：

1. Python 环境是否正确安装：`python --version`
2. Python 依赖是否完整：`pip install -r requirements.txt`
3. Python 引擎路径是否正确
4. 查看错误日志确认具体原因

### Q: 如何添加新的检测规则？

A: 在 `config/default.yaml` 的 `rules` 数组中添加新规则定义：

```yaml
- id: my_custom_rule
  name: 自定义规则
  description: 描述
  enabled: true
  severity: medium
  conditions:
    # 规则条件
```

### Q: 报告中的严重程度是如何计算的？

A: 严重程度评分基于多个因素：

- 违规类型（scope_violation > time_window_violation > route_violation）
- 违规持续时间
- 涉及的患者范围
- 是否为重复违规

评分映射到严重程度：

| 评分 | 严重程度 |
|------|----------|
| ≥80 | high |
| 50-79 | medium |
| 20-49 | low |
| <20 | info |

### Q: 支持哪些数据格式？

A: 当前支持：

- JSON（推荐）
- YAML（仅限同意书模板）
- CSV（输出）

---

## 技术支持

如遇到问题，请检查：

1. `docs/data-dictionary.md` - 数据字段说明
2. `docs/api-reference.md` - API 参考文档
3. `config/README.md` - 配置说明

如需进一步帮助，请提交 Issue。