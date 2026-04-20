/**
 * 医嘱数据验证器
 * 检查医嘱 JSON 数据格式正确性、必填字段、字段类型等
 */

export interface OrderValidationError {
  order_id?: string;
  field: string;
  message: string;
  severity: 'error' | 'warning';
}

const VALID_ORDER_TYPES = [
  '手术',
  '麻醉',
  '有创操作',
  '输血',
  '检查',
  '护理',
  '用药',
  '检查',
  '治疗',
  '营养',
  '康复',
];

function isISO8601(value: string): boolean {
  // 允许 0-6 位小数秒（微秒），时区偏移可选
  const isoPattern = /^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d{1,6})?(([+-]\d{2}:\d{2})|Z)?)?$/;
  return isoPattern.test(value);
}

function isNonEmptyString(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0;
}

function isValidObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isValidArray(value: unknown): value is unknown[] {
  return Array.isArray(value);
}

function validateOrder(order: unknown, orderIndex: number): OrderValidationError[] {
  const errors: OrderValidationError[] = [];

  if (!isValidObject(order)) {
    errors.push({
      field: `[${orderIndex}]`,
      message: `医嘱[${orderIndex}]格式无效：期望JSON对象，实际为${typeof order}`,
      severity: 'error',
    });
    return errors;
  }

  const orderObj = order as Record<string, unknown>;
  const orderId = (orderObj.order_id as string) || `索引${orderIndex}`;

  // === 必填字段校验 ===
  if (!isNonEmptyString(orderObj.order_id)) {
    errors.push({
      order_id: orderId,
      field: `order_id`,
      message: `缺少必填字段 order_id`,
      severity: 'error',
    });
  }

  if (!isNonEmptyString(orderObj.patient_id)) {
    errors.push({
      order_id: orderId,
      field: `patient_id`,
      message: `缺少必填字段 patient_id`,
      severity: 'error',
    });
  }

  if (!isNonEmptyString(orderObj.patient_name)) {
    errors.push({
      order_id: orderId,
      field: `patient_name`,
      message: `缺少必填字段 patient_name`,
      severity: 'error',
    });
  }

  if (!isNonEmptyString(orderObj.order_type)) {
    errors.push({
      order_id: orderId,
      field: `order_type`,
      message: `缺少必填字段 order_type`,
      severity: 'error',
    });
  } else if (!VALID_ORDER_TYPES.includes(orderObj.order_type as string)) {
    errors.push({
      order_id: orderId,
      field: `order_type`,
      message: `order_type 值「${orderObj.order_type}」不在已知类型列表中（${VALID_ORDER_TYPES.join(' / ')}）`,
      severity: 'warning',
    });
  }

  if (!isNonEmptyString(orderObj.action)) {
    errors.push({
      order_id: orderId,
      field: `action`,
      message: `缺少必填字段 action`,
      severity: 'error',
    });
  }

  if (!isNonEmptyString(orderObj.start_time)) {
    errors.push({
      order_id: orderId,
      field: `start_time`,
      message: `缺少必填字段 start_time`,
      severity: 'error',
    });
  } else if (!isISO8601(orderObj.start_time as string)) {
    errors.push({
      order_id: orderId,
      field: `start_time`,
      message: `start_time「${orderObj.start_time}」不是有效的 ISO 8601 格式（期望 YYYY-MM-DD 或 YYYY-MM-DDTHH:MM:SS）`,
      severity: 'error',
    });
  }

  // === 可选字段类型校验 ===
  if (orderObj.drug_name !== undefined && orderObj.drug_name !== null && typeof orderObj.drug_name !== 'string') {
    errors.push({
      order_id: orderId,
      field: `drug_name`,
      message: `drug_name 必须是字符串类型，实际为${typeof orderObj.drug_name}`,
      severity: 'error',
    });
  }

  if (orderObj.dosage !== undefined && orderObj.dosage !== null && typeof orderObj.dosage !== 'string') {
    errors.push({
      order_id: orderId,
      field: `dosage`,
      message: `dosage 必须是字符串类型，实际为${typeof orderObj.dosage}`,
      severity: 'error',
    });
  }

  if (orderObj.route !== undefined && orderObj.route !== null && typeof orderObj.route !== 'string') {
    errors.push({
      order_id: orderId,
      field: `route`,
      message: `route 必须是字符串类型，实际为${typeof orderObj.route}`,
      severity: 'error',
    });
  }

  if (orderObj.department !== undefined && orderObj.department !== null && typeof orderObj.department !== 'string') {
    errors.push({
      order_id: orderId,
      field: `department`,
      message: `department 必须是字符串类型，实际为${typeof orderObj.department}`,
      severity: 'error',
    });
  }

  if (orderObj.ordered_by !== undefined && orderObj.ordered_by !== null && typeof orderObj.ordered_by !== 'string') {
    errors.push({
      order_id: orderId,
      field: `ordered_by`,
      message: `ordered_by 必须是字符串类型，实际为${typeof orderObj.ordered_by}`,
      severity: 'error',
    });
  }

  return errors;
}

function validateOrderData(data: unknown): OrderValidationError[] {
  const errors: OrderValidationError[] = [];

  if (!isValidObject(data) && !isValidArray(data)) {
    errors.push({
      field: 'root',
      message: '数据格式无效：期望JSON对象或数组',
      severity: 'error',
    });
    return errors;
  }

  // 支持单条医嘱（对象）或批量（数组）
  const orders: unknown[] = isValidArray(data) ? data : [data];

  if (orders.length === 0) {
    errors.push({
      field: 'root',
      message: '医嘱数据不能为空',
      severity: 'error',
    });
    return errors;
  }

  for (let i = 0; i < orders.length; i++) {
    const orderErrors = validateOrder(orders[i], i);
    errors.push(...orderErrors);
  }

  return errors;
}

/**
 * 批量验证医嘱数据集
 */
function validateDataset(orderData: unknown): OrderValidationError[] {
  return validateOrderData(orderData);
}

/**
 * 格式化错误信息为友好字符串
 */
function formatError(error: OrderValidationError): string {
  const prefix = error.order_id ? `[${error.order_id}] ` : '';
  const severityTag = error.severity === 'warning' ? '[警告] ' : '';
  return `${severityTag}${prefix}${error.field}: ${error.message}`;
}

/**
 * 验证医嘱数据并返回格式化的错误报告
 */
export function validateOrderDetailed(data: unknown): {
  valid: boolean;
  errors: OrderValidationError[];
  formatted: string[];
} {
  const errors = validateOrderData(data);
  const formatted = errors.map(formatError);
  return {
    valid: errors.filter(e => e.severity === 'error').length === 0,
    errors,
    formatted,
  };
}

export { validateOrder, validateOrderData, validateDataset, formatError };
