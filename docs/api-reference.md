# API 参考文档

本文档详细描述知情同意书合规检测系统的编程接口。

## 目录

- [Python API](#python-api)
  - [数据适配层](#数据适配层)
  - [同意书解析引擎](#同意书解析引擎)
  - [规则引擎](#规则引擎)
  - [报告生成器](#报告生成器)
  - [CLI 入口](#cli-入口)
- [TypeScript API](#typescript-api)
  - [配置管理](#配置管理)
  - [Python 桥接层](#python-桥接层)
  - [报告生成器](#报告生成器-typescript)
  - [数据验证器](#数据验证器)

---

## Python API

### 数据适配层

**文件**: `src/data_adapter.py`

#### `ConsentForm`

同意书数据结构。

```python
@dataclass
class ConsentForm:
    form_id: str
    patient_id: str
    patient_name: str
    form_type: str
    department: str
    doctor_name: str
    consent_items: List[ConsentItem]
    effective_time: datetime
    expiry_time: datetime
    signatures: List[Signature]
    status: str = "active"
```

#### `ConsentItem`

同意条款数据结构。

```python
@dataclass
class ConsentItem:
    item_id: str
    item_type: str  # scope, forbidden, conditional
    allowed_actions: List[str] = field(default_factory=list)
    forbidden_actions: List[str] = field(default_factory=list)
    scope_conditions: Dict = field(default_factory=dict)
    time_window: Dict = field(default_factory=dict)
    constraints: Dict = field(default_factory=dict)
```

#### `MedicalOrder`

医嘱数据结构。

```python
@dataclass
class MedicalOrder:
    order_id: str
    patient_id: str
    patient_name: str
    order_type: str
    order_category: str
    action: str
    dosage: Optional[str] = None
    route: Optional[str] = None
    frequency: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    department: str
    doctor_name: str
    status: str = "active"
```

#### `simulate_consent_forms()`

生成模拟同意书数据。

```python
def simulate_consent_forms() -> List[ConsentForm]:
    """
    生成3类同意书（手术/麻醉/有创操作）各含多种 consent_items

    Returns:
        List[ConsentForm]: 模拟同意书列表
    """
```

#### `simulate_orders()`

生成模拟医嘱数据。

```python
def simulate_orders() -> List[MedicalOrder]:
    """
    生成患者模拟医嘱数据（覆盖同意书范围内外各类操作）

    Returns:
        List[MedicalOrder]: 模拟医嘱列表
    """
```

#### `load_from_json()`

从 JSON 文件加载数据。

```python
def load_from_json(file_path: str, data_type: str) -> Any:
    """
    从 JSON 文件加载真实数据

    Args:
        file_path: JSON 文件路径
        data_type:数据类型 ('consent' 或 'orders')

    Returns:
        加载的数据对象
    """
```

---

### 同意书解析引擎

**文件**: `src/consent_parser.py`

#### `ConsentRule`

同意规则数据结构。

```python
@dataclass
class ConsentRule:
    rule_id: str
    form_id: str
    item_type: str
    allowed_actions: List[str]
    forbidden_actions: List[str]
    scope_conditions: Dict
    time_window: Dict
```

#### `parse_consent_item()`

解析单个同意书条款。

```python
def parse_consent_item(form: ConsentForm, item: ConsentItem) -> ConsentRule:
    """
    解析单个同意书条款为结构化规则

    Args:
        form: 同意书对象
        item: 同意条款对象

    Returns:
        ConsentRule: 解析后的规则
    """
```

#### `extract_keywords()`

使用正则提取约束关键词。

```python
def extract_keywords(text: str) -> Dict[str, List[str]]:
    """
    用正则提取「仅限于XXX」「禁止XXX」「不超过XXX」等约束

    Args:
        text: 同意书文本

    Returns:
        Dict: 提取的关键词及对应值
    """
```

#### `normalize_rule()`

标准化解析结果。

```python
def normalize_rule(rule: Dict) -> ConsentRule:
    """
    将解析结果标准化为 ConsentRule

    Args:
        rule: 原始解析结果

    Returns:
        ConsentRule: 标准化的规则
    """
```

#### `parse_consent_form()`

批量解析整个同意书。

```python
def parse_consent_form(form: ConsentForm) -> List[ConsentRule]:
    """
    解析整个同意书的所有条款

    Args:
        form: 同意书对象

    Returns:
        List[ConsentRule]: 规则列表
    """
```

---

### 规则引擎

**文件**: `src/rules_engine.py`

#### `Violation`

违规记录数据结构。

```python
@dataclass
class Violation:
    violation_id: str
    form_id: str
    order_id: str
    violation_type: str
    severity: str
    description: str
    evidence: List[str]
    details: Dict
    suggested_remediation: str
    detected_at: datetime
```

#### `check_scope_violation()`

检测医嘱操作是否在同意书授权范围内。

```python
def check_scope_violation(
    order: MedicalOrder,
    rules: List[ConsentRule],
    patient_id: str
) -> Optional[Violation]:
    """
    检测医嘱操作是否在同意书授权范围内

    Args:
        order: 医嘱对象
        rules: 同意规则列表
        patient_id: 患者ID

    Returns:
        Violation 或 None（无违规）
    """
```

#### `check_time_window_violation()`

检测医嘱时间是否在同意书有效期内。

```python
def check_time_window_violation(
    order: MedicalOrder,
    rules: List[ConsentRule]
) -> Optional[Violation]:
    """
    检测医嘱时间是否在同意书有效期内

    Args:
        order: 医嘱对象
        rules: 同意规则列表

    Returns:
        Violation 或 None（无违规）
    """
```

#### `check_route_violation()`

检测给药途径是否匹配。

```python
def check_route_violation(
    order: MedicalOrder,
    rules: List[ConsentRule]
) -> Optional[Violation]:
    """
    检测给药途径是否与同意书授权相符

    Args:
        order: 医嘱对象
        rules: 同意规则列表

    Returns:
        Violation 或 None（无违规）
    """
```

#### `check_dosage_violation()`

检测剂量是否超出同意范围。

```python
def check_dosage_violation(
    order: MedicalOrder,
    rules: List[ConsentRule]
) -> Optional[Violation]:
    """
    检测剂量是否超出同意范围

    Args:
        order: 医嘱对象
        rules: 同意规则列表

    Returns:
        Violation 或 None（无违规）
    """
```

#### `check_multi_consent_conflict()`

检测同一患者多份同意书之间的矛盾。

```python
def check_multi_consent_conflict(
    forms: List[ConsentForm]
) -> List[Violation]:
    """
    检测同一患者多份同意书之间的授权冲突

    Args:
        forms: 同意书列表

    Returns:
        List[Violation]: 违规列表
    """
```

#### `detect_violations()`

批量检测主函数。

```python
def detect_violations(
    forms: List[ConsentForm],
    orders: List[MedicalOrder]
) -> List[Violation]:
    """
    批量检测违规

    Args:
        forms: 同意书列表
        orders: 医嘱列表

    Returns:
        List[Violation]: 违规列表
    """
```

---

### 报告生成器

**文件**: `src/report_generator.py`

#### `generate_violation_report()`

生成违规汇总报告。

```python
def generate_violation_report(
    violations: List[Violation],
    forms: List[ConsentForm],
    orders: List[MedicalOrder]
) -> Dict:
    """
    生成违规汇总报告

    Args:
        violations: 违规列表
        forms: 同意书列表
        orders: 医嘱列表

    Returns:
        Dict: 报告数据
    """
```

#### `group_by_patient()`

按患者分组违规记录。

```python
def group_by_patient(violations: List[Violation]) -> Dict[str, List[Violation]]:
    """
    按患者分组违规记录

    Args:
        violations: 违规列表

    Returns:
        Dict: {patient_id: [violations]}
    """
```

#### `group_by_dept()`

按科室分组违规记录。

```python
def group_by_dept(violations: List[Violation]) -> Dict[str, List[Violation]]:
    """
    按科室分组违规记录

    Args:
        violations: 违规列表

    Returns:
        Dict: {department: [violations]}
    """
```

#### `generate_remediation_suggestions()`

生成规则化整改建议。

```python
def generate_remediation_suggestions(violation: Violation) -> str:
    """
    为违规生成规则化整改建议

    Args:
        violation: 违规对象

    Returns:
        str: 整改建议文本
    """
```

#### `to_json()`

导出为 JSON 格式。

```python
def to_json(report: Dict, file_path: str = None) -> str:
    """
    导出为 JSON 格式

    Args:
        report: 报告数据
        file_path: 输出文件路径（可选）

    Returns:
        str: JSON 字符串
    """
```

#### `to_csv()`

导出为 CSV 格式。

```python
def to_csv(report: Dict, file_path: str = None) -> str:
    """
    导出为 CSV 格式

    Args:
        report: 报告数据
        file_path: 输出文件路径（可选）

    Returns:
        str: CSV 字符串
    """
```

---

### CLI 入口

**文件**: `src/main.py`

#### `main()`

CLI 主入口。

```bash
python -m src.main [OPTIONS]

Options:
  --consent-file PATH     同意书 JSON 文件路径
  --orders-file PATH       医嘱 JSON 文件路径
  --output PATH            输出文件路径
  --format [json|csv|html] 输出格式 (默认: json)
  --verbose                显示详细输出
  --help                   显示帮助信息
```

#### 示例

```bash
# 基本用法
python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json

# 指定输出格式和路径
python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --format html --output report.html

# 详细输出
python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --verbose
```

---

## TypeScript API

### 配置管理

**文件**: `src-ts/config/index.ts`

#### `loadConfig()`

加载 YAML 配置文件。

```typescript
function loadConfig(configPath?: string): Config
```

#### `getRuleConfig()`

获取特定规则配置。

```typescript
function getRuleConfig(ruleId: string): RuleConfig | undefined
```

#### `getSeverityThresholds()`

获取严重程度阈值。

```typescript
function getSeverityThresholds(): SeverityThresholds
```

#### `validateConfig()`

验证配置有效性。

```typescript
function validateConfig(config: Config): ValidationResult
```

---

### Python 桥接层

**文件**: `src-ts/python-bridge.ts`

#### `runPythonEngine()`

运行 Python 引擎。

```typescript
async function runPythonEngine(
  args: PythonEngineArgs
): Promise<PythonEngineResult>
```

#### `parseJsonOutput()`

解析 Python JSON 输出。

```typescript
function parseJsonOutput(output: string): any
```

#### `handlePythonError()`

处理 Python 错误。

```typescript
function handlePythonError(error: Error): void
```

---

### 报告生成器 (TypeScript)

**文件**: `src-ts/report-generator.ts`

#### `loadTemplate()`

读取 HTML 模板。

```typescript
async function loadTemplate(templatePath?: string): Promise<string>
```

#### `populateSummary()`

填充汇总数据。

```typescript
function populateSummary(data: DetectionResult): SummaryData
```

#### `generateReport()`

生成完整 HTML 报告。

```typescript
async function generateReport(
  data: DetectionResult,
  outputPath: string
): Promise<string>
```

---

### 数据验证器

**文件**: `src-ts/validators/consent-validator.ts`

#### `validateConsentForm()`

验证同意书格式。

```typescript
function validateConsentForm(form: any): ValidationResult
```

#### `validateOrder()`

验证医嘱格式。

```typescript
function validateOrder(order: any): ValidationResult
```

#### `validateDataset()`

批量验证数据集。

```typescript
function validateDataset(
  data: any[],
  type: 'consent' | 'orders'
): DatasetValidationResult
```

---

## 数据类型

### 严重程度 (Severity)

```typescript
type Severity = 'high' | 'medium' | 'low' | 'info'
```

### 违规类型 (ViolationType)

```typescript
type ViolationType =
  | 'scope_violation'
  | 'time_window_violation'
  | 'route_violation'
  | 'dosage_violation'
  | 'multi_consent_conflict'
  | 'repeated_operation'
  | 'unauthorized_procedure'
  | 'expired_consent'
```

### 检测结果 (DetectionResult)

```typescript
interface DetectionResult {
  result_id: string
  detection_time: string
  total_forms: number
  total_orders: number
  violations: Violation[]
  summary: ReportSummary
  metadata?: object
}
```

---

## 错误代码

| 代码 | 说明 |
|------|------|
| E001 | Python 引擎调用超时 |
| E002 | Python 引擎执行错误 |
| E003 | 数据文件格式错误 |
| E004 | 配置文件格式错误 |
| E005 | 输出目录创建失败 |
| E006 | 模板文件未找到 |
| E007 | 缺少必需数据字段 |