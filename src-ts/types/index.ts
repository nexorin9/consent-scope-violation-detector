/**
 * 类型定义统一导出
 */

// Consent types
export {
  ConsentItem,
  ConsentForm,
  ConsentRule,
  ConsentTemplate,
  Signature
} from './consent';

// Order types
export { MedicalOrder } from './order';

// Violation types
export {
  ViolationType,
  Severity,
  Violation
} from './violation';

// Result types
export {
  ReportSummary,
  PatientViolationGroup,
  DepartmentViolationGroup,
  SeverityViolationGroup,
  RemediationSuggestion,
  DetectionResult,
  ViolationReport
} from './result';
