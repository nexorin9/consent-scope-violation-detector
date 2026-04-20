# 配置说明

本目录包含知情同意书合规范围实时比对与矛盾检测系统的配置文件。

## 目录结构

```
config/
├── default.yaml    # 默认配置文件
└── README.md       # 本说明文档
```

## 配置文件格式

配置文件采用 YAML 格式，主要包含以下配置项：

### version

配置版本号，当前为 `1.0.0`。

### rules

规则配置数组，每条规则包含：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 规则唯一标识 |
| name | string | 规则名称 |
| description | string | 规则描述 |
| enabled | boolean | 是否启用 |
| severity | string | 严重程度 (high/medium/low) |
| conditions | object | 规则条件配置 |

#### 内置规则

1. **scope_violation** - 操作范围违规
   - 检测医嘱操作是否超出同意书授权范围
   - 严重程度：高

2. **time_window_violation** - 时间窗口违规
   - 检测医嘱时间是否超出同意书有效期
   - 严重程度：高

3. **route_violation** - 给药途径违规
   - 检测给药途径是否与同意书授权相符
   - 严重程度：中

4. **dosage_violation** - 剂量违规
   - 检测用药剂量是否超出同意范围
   - 支持容差百分比配置
   - 严重程度：中

5. **multi_consent_conflict** - 多份同意书矛盾
   - 检测同一患者多份同意书之间的授权冲突
   - 严重程度：高

### severityThresholds

严重程度评分阈值（0-100）：

- **high**: 80+
- **medium**: 50-79
- **low**: 20-49

### output

输出配置：

- **type**: 输出格式 (json/csv/html)
- **path**: 输出目录
- **includeTimestamp**: 是否在文件名中包含时间戳

### pythonEngine

Python 引擎配置：

- **path**: Python 引擎路径（相对于项目根目录）
- **timeout**: 执行超时时间（毫秒）

### logLevel

日志级别：debug | info | warn | error

## 使用方法

### 在代码中加载配置

```typescript
import { loadConfig, getConfig, getRuleConfig, getSeverityThresholds } from './config';

// 加载默认配置
const config = loadConfig();

// 加载自定义配置
const customConfig = loadConfig('./config/my-config.yaml');

// 获取特定规则配置
const rule = getRuleConfig('scope_violation');

// 获取严重程度阈值
const thresholds = getSeverityThresholds();
```

### 验证配置

```typescript
import { loadConfig, validateConfig } from './config';

const config = loadConfig();
const result = validateConfig(config);

if (!result.valid) {
  console.error('配置错误:', result.errors);
}
```

## 自定义配置

可以创建自定义配置文件覆盖默认配置：

```yaml
version: "1.0.0"

# 自定义规则阈值
severityThresholds:
  high: 90
  medium: 60
  low: 30

# 自定义输出路径
output:
  type: json
  path: ./my-output
  includeTimestamp: false

# 禁用特定规则
rules:
  - id: dosage_violation
    enabled: false
```

## 注意事项

1. 配置文件中 `version` 字段必须存在
2. `severityThresholds` 的值必须满足：high > medium > low
3. 规则的 `severity` 只能是 high/medium/low 之一
4. 启用/禁用规则通过 `enabled` 字段控制