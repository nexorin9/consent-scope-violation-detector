# 示例数据说明

本目录包含用于演示和测试「知情同意书合规范围实时比对与矛盾检测系统」的示例数据集。

---

## 文件列表

| 文件名 | 类型 | 说明 |
|--------|------|------|
| `sample_consent_forms.json` | JSON | 模拟知情同意书数据（含手术/麻醉/有创操作三类，共约24份） |
| `sample_orders.json` | JSON | 模拟 HIS 医嘱数据（10名患者，包含正常与违规场景，共约70条） |
| `consent_templates.yaml` | YAML | 同意书模板定义（供解析引擎提取规则使用） |

---

## 数据格式说明

### 1. 同意书数据（sample_consent_forms.json）

每条记录为一份知情同意书：

```json
{
  "form_id": "CF-SURG-0001",          // 同意书唯一标识
  "patient_id": "P000001",             // 患者ID
  "patient_name": "张伟",              // 患者姓名
  "form_type": "手术知情同意书",        // 同意书类型（手术/麻醉/有创操作）
  "consent_items": [                   // 同意条款列表
    {
      "item_type": "手术",              // 条款类型
      "allowed_action": "腹腔镜胆囊切除术",  // 授权操作
      "scope": {                       // 范围约束
        "body_part": "腹腔镜",
        "duration_minutes": 120,
        "anesthesia_type": "全麻"
      },
      "constraints": {                 // 额外约束
        "max_dosage": null,
        "emergency_only": false
      }
    }
  ],
  "effective_time": "2026-04-01T08:00:00",  // 生效时间（ISO格式）
  "expiry_time": "2026-04-08T08:00:00",     // 过期时间（ISO格式）
  "signatures": [
    {"type": "patient", "time": "2026-04-01T08:00:00", "status": "signed"},
    {"type": "doctor",  "time": "2026-04-01T08:00:00", "status": "signed"}
  ],
  "department": "肝胆外科",            // 科室
  "doctor_name": "李医生"              // 主治医生
}
```

**同意书类型**：
- `手术知情同意书` — 手术操作授权
- `麻醉知情同意书` — 麻醉方式授权
- `有创操作知情同意书` — 穿刺/引流等有创操作授权

---

### 2. 医嘱数据（sample_orders.json）

每条记录为一个 HIS 医嘱：

```json
{
  "order_id": "ORD-000001",           // 医嘱唯一标识
  "patient_id": "P000001",            // 患者ID
  "patient_name": "张伟",             // 患者姓名
  "order_type": "手术",               // 医嘱类型
  "action": "腹腔镜胆囊切除术",        // 具体操作
  "drug_name": null,                  // 药品名称（用药医嘱时填写）
  "dosage": null,                     // 剂量（用药医嘱时填写）
  "route": null,                      // 给药途径（用药医嘱时填写）
  "start_time": "2026-04-02T10:00:00", // 医嘱开始时间（ISO格式）
  "department": "肝胆外科",            // 科室
  "ordered_by": "张医生"              // 开单医生
}
```

**医嘱类型**：
- `手术` — 手术操作
- `麻醉` — 麻醉操作
- `有创操作` — 穿刺/引流等有创操作
- `输血` — 输血操作
- `用药` — 药物治疗
- `检查` — 检查申请

---

### 3. 同意书模板（consent_templates.yaml）

YAML 格式，定义各类同意书的解析规则：

```yaml
templates:
  - template_id: "TMPL-SURG-001"
    form_type: "手术知情同意书"
    item_types:
      - item_type: "手术"
        keywords:
          allowed: [...]    # 授权关键词
          forbidden: [...]  # 禁止关键词
        severity_if_violated: "高"
    time_constraints:
      effective_days: 7     # 同意书有效期天数
    required_signatures:
      - type: "patient"
        required: true
```

---

## 覆盖的违规场景

示例数据刻意构造了以下违规场景，用于验证检测引擎：

| 场景编号 | 违规类型 | 说明 |
|----------|----------|------|
| 场景1 | 超范围手术 | 医嘱操作不在同意书授权手术范围内（如：同意书仅授权胆囊手术，但出现胃癌手术医嘱） |
| 场景2 | 超剂量用药 | 药物剂量超出常规范围（如：头孢呋辛 6g，通常单次≤1.5g） |
| 场景3 | 未授权有创操作 | 实施了未在有创操作同意书中授权的操作（如：肝穿刺活检未签署对应同意书） |
| 场景4 | 超出有效期 | 医嘱时间超出同意书有效期（如：7天有效期的手术同意书，10天后实施手术） |
| 正常场景 | — | 在授权范围内的手术、麻醉、输血、常规检查医嘱 |

---

## 使用示例

```bash
# 使用示例数据运行检测
cd ..
python src/main.py \
  --consent-file data/sample_consent_forms.json \
  --orders-file data/sample_orders.json \
  --format json

# 或通过 Node.js CLI
cd src-ts
npm run detect -- -c ../data/sample_consent_forms.json -O ../data/sample_orders.json
```

---

## 数据生成脚本

示例数据由 `src/data_adapter.py` 自动生成，如需重新生成：

```bash
cd ..
python src/data_adapter.py
# 输出到 data/sample_consent_forms.json 和 data/sample_orders.json
```
