/**
 * validate command - Validate input data format
 */

import { Command } from 'commander';
import * as fs from 'fs-extra';
import {
  validateConsentFormDetailed,
} from '../validators/consent-validator';
import {
  validateOrderDetailed,
} from '../validators/order-validator';

export async function validateCommand(options: {
  consent: string;
  orders: string;
}): Promise<void> {
  const { consent, orders } = options;

  let hasErrors = false;

  // Validate consent file
  if (!fs.existsSync(consent)) {
    console.error(`错误: 同意书文件不存在: ${consent}`);
    process.exit(1);
  }

  try {
    const consentData = await fs.readJson(consent);
    const result = validateConsentFormDetailed(consentData);

    if (result.valid) {
      console.log('✓ 同意书数据格式正确');
    } else {
      console.error('✗ 同意书数据格式错误:');
      result.formatted.forEach(err => console.error(`  - ${err}`));
      hasErrors = true;
    }

    // Show warnings even if valid
    const warnings = result.errors.filter(e => e.severity === 'warning');
    if (warnings.length > 0) {
      console.warn(`  ⚠ ${warnings.length} 条警告（非阻断）:`);
      warnings.forEach(w => console.warn(`    - ${w.field}: ${w.message}`));
    }
  } catch (error) {
    console.error(`错误: 无法读取同意书文件: ${error}`);
    process.exit(1);
  }

  // Validate orders file
  if (!fs.existsSync(orders)) {
    console.error(`错误: 医嘱文件不存在: ${orders}`);
    process.exit(1);
  }

  try {
    const ordersData = await fs.readJson(orders);
    const result = validateOrderDetailed(ordersData);

    if (result.valid) {
      console.log('✓ 医嘱数据格式正确');
    } else {
      console.error('✗ 医嘱数据格式错误:');
      result.formatted.forEach(err => console.error(`  - ${err}`));
      hasErrors = true;
    }

    // Show warnings even if valid
    const warnings = result.errors.filter(e => e.severity === 'warning');
    if (warnings.length > 0) {
      console.warn(`  ⚠ ${warnings.length} 条警告（非阻断）:`);
      warnings.forEach(w => console.warn(`    - ${w.field}: ${w.message}`));
    }
  } catch (error) {
    console.error(`错误: 无法读取医嘱文件: ${error}`);
    process.exit(1);
  }

  if (hasErrors) {
    console.error('\n数据格式验证失败');
    process.exit(1);
  } else {
    console.log('\n所有数据格式验证通过!');
  }
}
