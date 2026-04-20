/**
 * 检测结果相关类型定义
 * 用于封装检测引擎输出的完整结果
 */

import { Violation } from './violation';
import { ConsentForm } from './consent';
import { MedicalOrder } from './order';

/** 汇总统计数据 */
export interface ReportSummary {
  total_violations: number;
  high_severity_count: number;
  medium_severity_count: number;
  low_severity_count: number;
  departments_involved: string[];
  patients_affected: number;
  violation_types: Record<string, number>;
  detection_time: string;
}

/** 按患者分组的违规记录 */
export interface PatientViolationGroup {
  patient_id: string;
  patient_name: string;
  violations: Violation[];
  department?: string;
}

/** 按科室分组的违规记录 */
export interface DepartmentViolationGroup {
  department: string;
  violations: Violation[];
  patient_count: number;
}

/** 按严重程度分组的违规记录 */
export interface SeverityViolationGroup {
  severity: string;
  violations: Violation[];
  count: number;
}

/** 整改建议 */
export interface RemediationSuggestion {
  violation_id: string;
  description: string;
  suggested_action: string;
  priority: 'high' | 'medium' | 'low';
  target_department?: string;
  target_patient_id?: string;
}

/** 完整检测结果 */
export interface DetectionResult {
  summary: ReportSummary;
  violations: Violation[];
  patients: PatientViolationGroup[];
  departments: DepartmentViolationGroup[];
  severities: SeverityViolationGroup[];
  suggestions: RemediationSuggestion[];
  metadata: {
    consent_forms_count: number;
    orders_count: number;
    rules_count: number;
    detected_at: string;
    engine_version: string;
  };
}

/** 违规报告导出格式 */
export interface ViolationReport {
  version: string;
  generated_at: string;
  result: DetectionResult;
}
