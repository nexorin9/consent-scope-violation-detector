/**
 * 同意书相关类型定义
 * 对应 Python 层 ConsentItem, ConsentForm, ConsentRule 数据结构
 */

/** 同意书条款 */
export interface ConsentItem {
  item_type: string;           // e.g., "手术", "麻醉", "有创操作", "输血", "特殊检查"
  allowed_action: string;       // 允许的操作
  scope: Record<string, any>;   // 范围约束
  constraints?: Record<string, any>;  // 额外约束
}

/** 签名结构 */
export interface Signature {
  type: string;      // "patient", "doctor", "anesthesiologist"
  time: string;     // ISO 格式时间
  status: string;   // "signed"
}

/** 知情同意书 */
export interface ConsentForm {
  form_id: string;
  patient_id: string;
  patient_name: string;
  form_type: string;           // 手术知情同意书 / 麻醉知情同意书 / 有创操作知情同意书
  effective_time: string;       // ISO 格式时间
  consent_items: ConsentItem[];
  expiry_time?: string;         // 可选过期时间
  signatures?: Signature[];
  department?: string;
  doctor_name?: string;
}

/** 同意书规则 */
export interface ConsentRule {
  rule_id: string;
  form_id: string;
  item_type: string;            // 手术/麻醉/有创操作/输血/特殊检查
  allowed_actions: string[];    // 允许的操作列表
  forbidden_actions: string[];  // 禁止的操作列表
  scope_conditions: Record<string, any>;  // 范围条件
  time_window: Record<string, any>;       // 时间窗口
  keywords?: string[];          // 提取的关键词
  raw_text?: string;            // 原始条款文本
}

/** 同意书模板 */
export interface ConsentTemplate {
  template_id: string;
  form_type: string;
  item_type: string;
  patterns: Array<{
    type: string;
    pattern: string;
    description: string;
  }>;
  default_scope: Record<string, any>;
}
