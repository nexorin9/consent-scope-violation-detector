/**
 * 违规相关类型定义
 * 对应 Python 层 Violation, ViolationType, Severity 数据结构
 */

/** 违规类型枚举 */
export enum ViolationType {
  SCOPE = "scope",           // 范围违规
  FORBIDDEN = "forbidden",   // 禁止操作
  TIME_WINDOW = "time_window", // 时间窗口违规
  ROUTE = "route",           // 途径违规
  DOSAGE = "dosage",         // 剂量违规
  BODY_PART = "body_part"    // 部位违规
}

/** 严重程度枚举 */
export enum Severity {
  HIGH = "high",     // 高危：直接违规，需立即处理
  MEDIUM = "medium",  // 中危：疑似违规，需人工核实
  LOW = "low"         // 低危：轻微偏离，建议关注
}

/** 违规记录 */
export interface Violation {
  violation_id: string;
  form_id: string;
  order_id: string;
  patient_id: string;
  patient_name: string;
  violation_type: string;   // ViolationType.value
  severity: string;         // Severity.value
  description: string;     // 违规描述
  evidence?: string[];      // 证据列表
  suggested_action?: string;  // 建议处理措施
  detected_at?: string;     // 检测时间
}
