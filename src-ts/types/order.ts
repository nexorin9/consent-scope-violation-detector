/**
 * 医嘱相关类型定义
 * 对应 Python 层 MedicalOrder 数据结构
 */

/** 医疗医嘱 */
export interface MedicalOrder {
  order_id: string;
  patient_id: string;
  patient_name: string;
  order_type: string;    // 手术 / 麻醉 / 有创操作 / 输血 / 检查 / 护理 / 用药
  action: string;        // 具体操作
  start_time: string;    // ISO 格式时间
  drug_name?: string;    // 药品名称（如果有）
  dosage?: string;       // 剂量
  route?: string;        // 途径
  department?: string;
  ordered_by?: string;
}
