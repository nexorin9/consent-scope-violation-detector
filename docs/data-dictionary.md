# 数据字段说明

本文档详细说明知情同意书合规检测系统的数据结构和字段定义。

## 目录

- [同意书数据 (ConsentForm)](#同意书数据-consentform)
- [同意条款 (ConsentItem)](#同意条款-consentitem)
- [医嘱数据 (MedicalOrder)](#医嘱数据-medicalorder)
- [违规记录 (Violation)](#违规记录-violation)
- [检测结果 (DetectionResult)](#检测结果-detectionresult)

---

## 同意书数据 (ConsentForm)

患者签署的知情同意书，包含一份同意书中包含的多个同意条款。

### 字段定义

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| form_id | string | 是 | 同意书唯一标识，格式：`CONS-{日期}-{序号}` |
| patient_id | string | 是 | 患者唯一标识，如住院号/门诊号 |
| patient_name | string | 是 | 患者姓名 |
| form_type | string | 是 | 同意书类型，见 [同意书类型表](#同意书类型) |
| department | string | 是 | 签署科室名称 |
| doctor_name | string | 是 | 主治医师姓名 |
| consent_items | ConsentItem[] | 是 | 同意条款列表 |
| effective_time | string (datetime) | 是 | 生效时间，ISO 8601 格式 |
| expiry_time | string (datetime) | 是 | 失效时间，ISO 8601 格式 |
| signatures | Signature[] | 是 | 签名列表 |
| status | string | 否 | 状态：`active`（有效）/ `cancelled`（已撤销）/ `expired`（已过期） |
| created_at | string (datetime) | 否 | 创建时间 |

### 同意书类型

| 类型值 | 说明 |
|--------|------|
| surgery | 手术知情同意书 |
| anesthesia | 麻醉知情同意书 |
| invasive_procedure | 有创操作知情同意书 |
| blood_transfusion | 输血知情同意书 |
| medication | 用药知情同意书 |
| examination | 检查知情同意书 |
| anesthesia_consultation | 麻醉会诊知情同意书 |
| refusal | 拒绝治疗声明书 |
| discharge | 出院知情同意书 |

### 签名 (Signature)

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| signer_type | string | 是 | 签名人类型：`patient`（患者）/`guardian`（监护人）/`authorized`（授权委托人） |
| signer_name | string | 是 | 签名人姓名 |
| signer_id | string | 否 | 签名人身份证号 |
| signed_time | string (datetime) | 是 | 签名时间 |
| fingerprint | string | 否 | 指纹数据（Base64编码） |
| photo | string | 否 | 手写签名照片（Base64编码） |

### JSON 示例

```json
{
  "form_id": "CONS-20260420-001",
  "patient_id": "P12345",
  "patient_name": "张三",
  "form_type": "surgery",
  "department": "骨科",
  "doctor_name": "李主任",
  "consent_items": [
    {
      "item_id": "ITEM-001",
      "item_type": "scope",
      "allowed_actions": ["手术", "麻醉", "术后镇痛"],
      "scope_conditions": {
        "surgery_type": ["骨折内固定术"],
        "anesthesia_type": ["全麻", "硬膜外麻醉"],
        "body_parts": ["左下肢"]
      },
      "time_window": {
        "start": "2026-04-20T08:00:00Z",
        "end": "2026-04-27T08:00:00Z"
      },
      "constraints": {
        "max_duration_days": 7,
        "allow_modification": true
      }
    }
  ],
  "effective_time": "2026-04-20T08:00:00Z",
  "expiry_time": "2026-04-27T08:00:00Z",
  "signatures": [
    {
      "signer_type": "patient",
      "signer_name": "张三",
      "signed_time": "2026-04-20T08:30:00Z"
    }
  ],
  "status": "active"
}
```

---

## 同意条款 (ConsentItem)

同意书中的单个条款，定义具体的操作授权范围。

### 字段定义

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| item_id | string | 是 | 条款唯一标识 |
| item_type | string | 是 | 条款类型：`scope`（范围）/ `forbidden`（禁止）/ `conditional`（条件性同意） |
| allowed_actions | string[] | 否 | 允许的操作列表（scope类型必填） |
| forbidden_actions | string[] | 否 | 禁止的操作列表（forbidden类型必填） |
| scope_conditions | object | 否 | 范围条件，见下方详细说明 |
| time_window | object | 否 | 时间窗口约束 |
| constraints | object | 否 | 其他约束条件 |

### 范围条件 (scope_conditions)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| surgery_type | string[] | 允许的手术类型 |
| anesthesia_type | string[] | 允许的麻醉类型 |
| body_parts | string[] | 允许的身体部位 |
| drug_names | string[] | 允许使用的药物名称 |
| max_dosage | object | 最大剂量限制，`{ "value": 100, "unit": "mg" }` |
| route | string[] | 允许的给药途径 |

### 时间窗口 (time_window)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| start | datetime | 窗口开始时间 |
| end | datetime | 窗口结束时间 |
| timezone | string | 时区，默认为 `Asia/Shanghai` |

---

## 医嘱数据 (MedicalOrder)

HIS系统中的医嘱记录。

### 字段定义

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| order_id | string | 是 | 医嘱唯一标识，格式：`ORD-{日期}-{序号}` |
| patient_id | string | 是 | 患者唯一标识 |
| patient_name | string | 是 | 患者姓名 |
| order_type | string | 是 | 医嘱类型，见 [医嘱类型表](#医嘱类型) |
| order_category | string | 是 | 医嘱类别：`长期`/`临时`/`出院带药` |
| action | string | 是 | 具体操作/药物名称 |
| dosage | string | 否 | 剂量，如 `500mg` |
| route | string | 否 | 给药途径：口服/静脉/肌肉注射/皮下注射/外用/雾化等 |
| frequency | string | 否 | 频次，如 `bid`（每日两次）、`tid`（每日三次） |
| start_time | string (datetime) | 是 | 医嘱开始时间 |
| end_time | string (datetime) | 否 | 医嘱结束时间（长期医嘱可能无结束时间） |
| department | string | 是 | 开具科室 |
| doctor_name | string | 是 | 开具医生 |
| status | string | 是 | 医嘱状态：`active`（执行中）/`completed`（已完成）/`cancelled`（已取消） |
| execution_records | ExecutionRecord[] | 否 | 执行记录列表 |

### 医嘱类型

| 类型值 | 说明 |
|--------|------|
| medication | 药物医嘱 |
| surgery | 手术医嘱 |
| anesthesia | 麻醉医嘱 |
| procedure | 有创操作医嘱 |
| examination | 检查医嘱 |
| laboratory | 检验医嘱 |
| blood_transfusion | 输血医嘱 |
| nursing | 护理医嘱 |
| diet | 饮食医嘱 |
| other | 其他 |

### 执行记录 (ExecutionRecord)

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| execution_time | datetime | 是 | 执行时间 |
| executor | string | 是 | 执行人 |
| result | string | 是 | 执行结果：`success`/`failed`/`partial` |
| notes | string | 否 | 备注 |

### JSON 示例

```json
{
  "order_id": "ORD-20260420-045",
  "patient_id": "P12345",
  "patient_name": "张三",
  "order_type": "medication",
  "order_category": "长期",
  "action": "头孢呋辛酯片",
  "dosage": "500mg",
  "route": "口服",
  "frequency": "bid",
  "start_time": "2026-04-20T08:00:00Z",
  "end_time": "2026-04-25T08:00:00Z",
  "department": "骨科",
  "doctor_name": "李主任",
  "status": "active",
  "execution_records": [
    {
      "execution_time": "2026-04-20T08:00:00Z",
      "executor": "护士王芳",
      "result": "success"
    }
  ]
}
```

---

## 违规记录 (Violation)

检测到的同意书与医嘱之间的违规记录。

### 字段定义

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| violation_id | string | 是 | 违规唯一标识，格式：`VIO-{日期}-{序号}` |
| form_id | string | 是 | 关联的同意书ID |
| order_id | string | 是 | 关联的医嘱ID |
| patient_id | string | 是 | 患者ID |
| patient_name | string | 是 | 患者姓名 |
| violation_type | string | 是 | 违规类型，见 [违规类型表](#违规类型) |
| severity | string | 是 | 严重程度：`high`（高危）/`medium`（中危）/`low`（低危）/`info`（提示） |
| severity_score | number | 是 | 严重程度评分（0-100） |
| description | string | 是 | 违规描述 |
| details | object | 否 | 违规详细信息 |
| evidence | string[] | 否 | 证据列表 |
| suggested_remediation | string | 否 | 建议整改措施 |
| detected_at | string (datetime) | 是 | 检测时间 |
| confirmed | boolean | 否 | 是否已确认 |
| confirmed_by | string | 否 | 确认人 |
| confirmed_at | datetime | 否 | 确认时间 |

### 违规类型

| 类型值 | 说明 |
|--------|------|
| scope_violation | 操作范围违规 |
| time_window_violation | 时间窗口违规 |
| route_violation | 给药途径违规 |
| dosage_violation | 剂量违规 |
| multi_consent_conflict | 多份同意书矛盾 |
| repeated_operation | 重复操作 |
| unauthorized_procedure | 未授权操作 |
| expired_consent | 同意书过期 |

### 详细信息 (details)

```json
{
  "allowed_scope": ["手术", "麻醉"],
  "actual_action": "输血",
  "reason": "操作不在授权范围内",
  "consent_item_id": "ITEM-001",
  "time_difference_hours": 48
}
```

---

## 检测结果 (DetectionResult)

完整检测流程的结果汇总。

### 字段定义

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| result_id | string | 是 | 结果唯一标识 |
| detection_time | datetime | 是 | 检测时间 |
| total_forms | number | 是 | 检测的同意书总数 |
| total_orders | number | 是 | 检测的医嘱总数 |
| violations | Violation[] | 是 | 违规记录列表 |
| summary | ReportSummary | 是 | 汇总统计 |
| metadata | object | 否 | 元数据 |

### 汇总统计 (ReportSummary)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| total_violations | number | 违规总数 |
| high_severity_count | number | 高危违规数 |
| medium_severity_count | number | 中危违规数 |
| low_severity_count | number | 低危违规数 |
| departments_involved | string[] | 涉及的科室列表 |
| patients_involved | number | 涉及的患者数 |
| forms_checked | number | 检测的同意书数 |
| orders_checked | number | 检测的医嘱数 |
| detection_duration_ms | number | 检测耗时（毫秒） |

### JSON 示例

```json
{
  "result_id": "DET-20260420-001",
  "detection_time": "2026-04-20T15:30:00Z",
  "total_forms": 26,
  "total_orders": 75,
  "violations": [
    {
      "violation_id": "VIO-20260420-001",
      "form_id": "CONS-20260418-005",
      "order_id": "ORD-20260420-012",
      "patient_id": "P12345",
      "patient_name": "张三",
      "violation_type": "scope_violation",
      "severity": "high",
      "severity_score": 95,
      "description": "医嘱操作（输血）超出同意书授权范围（手术、麻醉）",
      "details": {
        "allowed_scope": ["手术", "麻醉"],
        "actual_action": "输血"
      },
      "detected_at": "2026-04-20T15:30:00Z"
    }
  ],
  "summary": {
    "total_violations": 5,
    "high_severity_count": 2,
    "medium_severity_count": 2,
    "low_severity_count": 1,
    "departments_involved": ["骨科", "内科", "ICU"],
    "patients_involved": 4,
    "forms_checked": 26,
    "orders_checked": 75,
    "detection_duration_ms": 1250
  }
}
```

---

## 数据文件

系统使用以下数据文件：

| 文件 | 说明 |
|------|------|
| `data/sample_consent_forms.json` | 示例同意书数据 |
| `data/sample_orders.json` | 示例医嘱数据 |
| `data/consent_templates.yaml` | 同意书模板定义 |

详见 [用户手册](user-guide.md)。