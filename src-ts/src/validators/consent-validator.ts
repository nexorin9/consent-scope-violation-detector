/**
 * 同意书数据验证器
 * 检查同意书 JSON 数据格式正确性、必填字段、字段类型等
 */

export interface ConsentValidationError {
  form_id?: string;
  field: string;
  message: string;
  severity: 'error' | 'warning';
}

const VALID_FORM_TYPES = [
  '手术知情同意书',
  '麻醉知情同意书',
  '有创操作知情同意书',
  '输血知情同意书',
  '特殊检查知情同意书',
  '知情同意书',
];

const VALID_ITEM_TYPES = [
  '手术',
  '麻醉',
  '有创操作',
  '输血',
  '特殊检查',
  '检查',
  '护理',
  '用药',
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

function validateConsentItem(item: unknown, itemIndex: number, formId: string): ConsentValidationError[] {
  const errors: ConsentValidationError[] = [];

  if (!isValidObject(item)) {
    errors.push({
      form_id: formId,
      field: `consent_items[${itemIndex}]`,
      message: `条款[${itemIndex}]格式无效：期望JSON对象，实际为${typeof item}`,
      severity: 'error',
    });
    return errors;
  }

  const itemObj = item as Record<string, unknown>;

  if (!isNonEmptyString(itemObj.item_type)) {
    errors.push({
      form_id: formId,
      field: `consent_items[${itemIndex}].item_type`,
      message: `条款[${itemIndex}]缺少必填字段 item_type 或格式无效`,
      severity: 'error',
    });
  } else if (!VALID_ITEM_TYPES.includes(itemObj.item_type as string)) {
    errors.push({
      form_id: formId,
      field: `consent_items[${itemIndex}].item_type`,
      message: `条款[${itemIndex}] item_type 值「${itemObj.item_type}」不在已知类型列表中（手术/麻醉/有创操作/输血/特殊检查/检查/护理/用药）`,
      severity: 'warning',
    });
  }

  if (!isNonEmptyString(itemObj.allowed_action)) {
    errors.push({
      form_id: formId,
      field: `consent_items[${itemIndex}].allowed_action`,
      message: `条款[${itemIndex}]缺少必填字段 allowed_action 或格式无效`,
      severity: 'error',
    });
  }

  if (itemObj.scope !== undefined && !isValidObject(itemObj.scope)) {
    errors.push({
      form_id: formId,
      field: `consent_items[${itemIndex}].scope`,
      message: `条款[${itemIndex}] scope 必须是对象类型`,
      severity: 'error',
    });
  }

  if (itemObj.constraints !== undefined && !isValidObject(itemObj.constraints)) {
    errors.push({
      form_id: formId,
      field: `consent_items[${itemIndex}].constraints`,
      message: `条款[${itemIndex}] constraints 必须是对象类型`,
      severity: 'error',
    });
  }

  return errors;
}

export function validateConsentForm(data: unknown): ConsentValidationError[] {
  const errors: ConsentValidationError[] = [];

  if (!isValidObject(data) && !isValidArray(data)) {
    errors.push({
      field: 'root',
      message: '数据格式无效：期望JSON对象或数组',
      severity: 'error',
    });
    return errors;
  }

  const forms: unknown[] = isValidArray(data) ? data : [data];

  for (let i = 0; i < forms.length; i++) {
    const form = forms[i];
    const formId = (form as Record<string, unknown>)?.form_id as string || `索引${i}`;

    if (!isValidObject(form)) {
      errors.push({
        field: `[${i}]`,
        message: `同意书[${i}]格式无效：期望JSON对象，实际为${typeof form}`,
        severity: 'error',
      });
      continue;
    }

    const formObj = form as Record<string, unknown>;

    if (!isNonEmptyString(formObj.form_id)) {
      errors.push({
        form_id: formId,
        field: `form_id`,
        message: `缺少必填字段 form_id`,
        severity: 'error',
      });
    }

    if (!isNonEmptyString(formObj.patient_id)) {
      errors.push({
        form_id: formId,
        field: `patient_id`,
        message: `缺少必填字段 patient_id`,
        severity: 'error',
      });
    }

    if (!isNonEmptyString(formObj.patient_name)) {
      errors.push({
        form_id: formId,
        field: `patient_name`,
        message: `缺少必填字段 patient_name`,
        severity: 'error',
      });
    }

    if (!isNonEmptyString(formObj.form_type)) {
      errors.push({
        form_id: formId,
        field: `form_type`,
        message: `缺少必填字段 form_type`,
        severity: 'error',
      });
    } else if (!VALID_FORM_TYPES.includes(formObj.form_type as string)) {
      errors.push({
        form_id: formId,
        field: `form_type`,
        message: `form_type 值「${formObj.form_type}」不在已知类型列表中（${VALID_FORM_TYPES.join(' / ')}）`,
        severity: 'warning',
      });
    }

    if (!isNonEmptyString(formObj.effective_time)) {
      errors.push({
        form_id: formId,
        field: `effective_time`,
        message: `缺少必填字段 effective_time`,
        severity: 'error',
      });
    } else if (!isISO8601(formObj.effective_time as string)) {
      errors.push({
        form_id: formId,
        field: `effective_time`,
        message: `effective_time「${formObj.effective_time}」不是有效的 ISO 8601 格式（期望 YYYY-MM-DD 或 YYYY-MM-DDTHH:MM:SS）`,
        severity: 'error',
      });
    }

    if (formObj.expiry_time !== undefined && formObj.expiry_time !== null) {
      if (!isNonEmptyString(formObj.expiry_time)) {
        errors.push({
          form_id: formId,
          field: `expiry_time`,
          message: `expiry_time 必须是非空字符串`,
          severity: 'error',
        });
      } else if (!isISO8601(formObj.expiry_time as string)) {
        errors.push({
          form_id: formId,
          field: `expiry_time`,
          message: `expiry_time「${formObj.expiry_time}」不是有效的 ISO 8601 格式`,
          severity: 'error',
        });
      } else if (formObj.effective_time) {
        const effective = new Date(formObj.effective_time as string);
        const expiry = new Date(formObj.expiry_time as string);
        if (effective >= expiry) {
          errors.push({
            form_id: formId,
            field: `expiry_time`,
            message: `expiry_time 不得早于 effective_time（有效时间${formObj.effective_time}，过期时间${formObj.expiry_time}）`,
            severity: 'error',
          });
        }
      }
    }

    if (formObj.consent_items === undefined) {
      errors.push({
        form_id: formId,
        field: `consent_items`,
        message: `缺少必填字段 consent_items`,
        severity: 'error',
      });
    } else if (!isValidArray(formObj.consent_items)) {
      errors.push({
        form_id: formId,
        field: `consent_items`,
        message: `consent_items 必须是数组类型，实际为${typeof formObj.consent_items}`,
        severity: 'error',
      });
    } else if (formObj.consent_items.length === 0) {
      errors.push({
        form_id: formId,
        field: `consent_items`,
        message: `consent_items 数组不能为空`,
        severity: 'error',
      });
    } else {
      for (let j = 0; j < formObj.consent_items.length; j++) {
        const itemErrors = validateConsentItem(formObj.consent_items[j], j, formId);
        errors.push(...itemErrors);
      }
    }

    if (formObj.signatures !== undefined) {
      if (!isValidArray(formObj.signatures)) {
        errors.push({
          form_id: formId,
          field: `signatures`,
          message: `signatures 必须是数组类型`,
          severity: 'error',
        });
      } else {
        for (let s = 0; s < (formObj.signatures as unknown[]).length; s++) {
          const sig = (formObj.signatures as unknown[])[s];
          if (!isValidObject(sig)) {
            errors.push({
              form_id: formId,
              field: `signatures[${s}]`,
              message: `签名[${s}]格式无效：期望对象`,
              severity: 'error',
            });
          } else {
            const sigObj = sig as Record<string, unknown>;
            if (!isNonEmptyString(sigObj.type)) {
              errors.push({
                form_id: formId,
                field: `signatures[${s}].type`,
                message: `签名[${s}]缺少 type 字段`,
                severity: 'error',
              });
            }
            if (!isNonEmptyString(sigObj.time)) {
              errors.push({
                form_id: formId,
                field: `signatures[${s}].time`,
                message: `签名[${s}]缺少 time 字段`,
                severity: 'error',
              });
            } else if (!isISO8601(sigObj.time as string)) {
              errors.push({
                form_id: formId,
                field: `signatures[${s}].time`,
                message: `签名[${s}].time「${sigObj.time}」不是有效的 ISO 8601 格式`,
                severity: 'error',
              });
            }
          }
        }
      }
    }
  }

  return errors;
}

export function validateDataset(consentData: unknown): ConsentValidationError[] {
  return validateConsentForm(consentData);
}

export function formatError(error: ConsentValidationError): string {
  const prefix = error.form_id ? `[${error.form_id}] ` : '';
  const severityTag = error.severity === 'warning' ? '[警告] ' : '';
  return `${severityTag}${prefix}${error.field}: ${error.message}`;
}

export function validateConsentFormDetailed(data: unknown): {
  valid: boolean;
  errors: ConsentValidationError[];
  formatted: string[];
} {
  const errors = validateConsentForm(data);
  const formatted = errors.map(formatError);
  return {
    valid: errors.filter(e => e.severity === 'error').length === 0,
    errors,
    formatted,
  };
}
