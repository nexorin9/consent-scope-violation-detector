/**
 * 彩色 CLI 输出模块
 * 提供违规检测结果的彩色终端输出功能
 */

import chalk, { Chalk } from 'chalk';
import { DetectionResult } from '../../types/result';
import { Violation, Severity, ViolationType } from '../../types/violation';

/**
 * 打印欢迎横幅
 */
export function printBanner(): void {
  console.log(`
${chalk.cyan('╔═══════════════════════════════════════════════════════════╗')}
${chalk.cyan('║')}  ${chalk.white.bold('知情同意书合规范围实时比对与矛盾检测系统')}  ${chalk.cyan('║')}
${chalk.cyan('║')}  ${chalk.gray('Consent Scope Violation Detector v1.0.0')}          ${chalk.cyan('║')}
${chalk.cyan('╚═══════════════════════════════════════════════════════════╝')}
  `);
}

/**
 * 获取严重程度对应的颜色
 */
function getSeverityColor(severity: string): typeof chalk.red {
  switch (severity.toLowerCase()) {
    case Severity.HIGH:
      return chalk.red;
    case Severity.MEDIUM:
      return chalk.yellow;
    case Severity.LOW:
      return chalk.blue;
    default:
      return chalk.gray;
  }
}

/**
 * 获取违规类型对应的中文描述
 */
function getViolationTypeLabel(vtype: string): string {
  switch (vtype.toLowerCase()) {
    case ViolationType.SCOPE:
      return '范围违规';
    case ViolationType.FORBIDDEN:
      return '禁止操作';
    case ViolationType.TIME_WINDOW:
      return '时间窗口违规';
    case ViolationType.ROUTE:
      return '途径违规';
    case ViolationType.DOSAGE:
      return '剂量违规';
    case ViolationType.BODY_PART:
      return '部位违规';
    default:
      return vtype;
  }
}

/**
 * 打印违规汇总统计
 */
export function printSummary(result: DetectionResult): void {
  const { summary } = result;

  console.log(chalk.bold('\n📊 检测结果汇总\n'));

  // 统计卡片
  const cards = [
    { label: '总违规数', value: summary.total_violations, color: chalk.white },
    { label: '高危', value: summary.high_severity_count, color: chalk.red },
    { label: '中危', value: summary.medium_severity_count, color: chalk.yellow },
    { label: '低危', value: summary.low_severity_count, color: chalk.blue },
  ];

  cards.forEach(card => {
    console.log(`  ${card.color.bold(card.value.toString().padStart(3))} ${card.label}`);
  });

  console.log(chalk.gray(`  ─────────────────────`));
  console.log(`  ${chalk.cyan(summary.departments_involved.length.toString().padStart(3))} 涉及科室`);
  console.log(`  ${chalk.cyan(summary.patients_affected.toString().padStart(3))} 涉及患者`);
  console.log(`  ${chalk.cyan(result.metadata.consent_forms_count.toString().padStart(3))} 同意书`);
  console.log(`  ${chalk.cyan(result.metadata.orders_count.toString().padStart(3))} 医嘱`);

  // 违规类型分布
  if (Object.keys(summary.violation_types).length > 0) {
    console.log(chalk.bold('\n🔍 违规类型分布\n'));
    for (const [type, count] of Object.entries(summary.violation_types)) {
      const typeLabel = getViolationTypeLabel(type);
      const bar = '█'.repeat(Math.min(count as number, 20));
      console.log(`  ${typeLabel.padEnd(12)} ${chalk.yellow(bar)} ${count}`);
    }
  }

  // 时间
  console.log(chalk.gray(`\n⏱️  检测时间: ${summary.detection_time}\n`));
}

/**
 * 打印单条违规详情
 */
export function printViolation(violation: Violation, index: number): void {
  const severityColor = getSeverityColor(violation.severity);
  const severityLabel = violation.severity.toUpperCase();
  const typeLabel = getViolationTypeLabel(violation.violation_type);

  console.log(chalk.bold(`\n${index + 1}. ${severityColor('⚠')} ${severityColor.bold(severityLabel)} - ${typeLabel}`));
  console.log(chalk.gray(`   ID: ${violation.violation_id}`));
  console.log(`   ${chalk.white('患者:')} ${violation.patient_name} ${chalk.gray(`(ID: ${violation.patient_id})`)}`);
  console.log(`   ${chalk.white('描述:')} ${violation.description}`);

  if (violation.evidence && violation.evidence.length > 0) {
    console.log(`   ${chalk.white('证据:')}`);
    violation.evidence.forEach((e: string) => {
      console.log(`     ${chalk.gray('•')} ${e}`);
    });
  }

  if (violation.suggested_action) {
    console.log(`   ${chalk.green('建议:')} ${violation.suggested_action}`);
  }

  if (violation.detected_at) {
    console.log(chalk.gray(`   时间: ${violation.detected_at}`));
  }
}

/**
 * 打印多条违规（简洁模式）
 */
export function printViolationsBrief(violations: Violation[]): void {
  if (violations.length === 0) {
    console.log(chalk.green('\n✅ 未检测到违规'));
    return;
  }

  console.log(chalk.bold(`\n📋 违规清单 (共 ${violations.length} 条)\n`));

  violations.forEach((v, i) => {
    const severityColor = getSeverityColor(v.severity);
    const severityTag = severityColor.bold(v.severity.toUpperCase().padEnd(5));
    const typeLabel = getViolationTypeLabel(v.violation_type).padEnd(8);

    console.log(
      `  ${chalk.gray(String(i + 1).padStart(2) + '.')}` +
      ` [${severityTag}] ${typeLabel}` +
      ` ${v.patient_name}` +
      chalk.gray(` - ${v.violation_id}`)
    );
  });
}

/**
 * 进度条类型
 */
export interface ProgressOptions {
  total: number;
  prefix?: string;
  width?: number;
}

/**
 * 创建进度条实例
 */
export class ProgressBar {
  private total: number;
  private current: number;
  private prefix: string;
  private width: number;

  constructor(options: ProgressOptions) {
    this.total = options.total;
    this.current = 0;
    this.prefix = options.prefix || '进度';
    this.width = options.width || 30;
  }

  /**
   * 更新进度
   */
  update(current: number): void {
    this.current = Math.min(current, this.total);
    this.render();
  }

  /**
   * 递增进度
   */
  increment(delta: number = 1): void {
    this.current = Math.min(this.current + delta, this.total);
    this.render();
  }

  /**
   * 完成进度条
   */
  complete(): void {
    this.current = this.total;
    this.render();
    process.stdout.write('\n');
  }

  /**
   * 渲染进度条
   */
  private render(): void {
    const filled = Math.round((this.current / this.total) * this.width);
    const empty = this.width - filled;
    const percentage = Math.round((this.current / this.total) * 100);

    const bar = chalk.cyan('█'.repeat(filled)) + chalk.gray('░'.repeat(empty));
    const percentageStr = percentage.toString().padStart(3) + '%';

    process.stdout.write(
      `\r  ${this.prefix}: |${bar}| ${percentageStr} (${this.current}/${this.total})    `
    );
  }
}

/**
 * 打印进度条（便捷函数）
 */
export function printProgress(current: number, total: number, label?: string): void {
  const prefix = label || '进度';
  const bar = new ProgressBar({ total, prefix });
  bar.update(current);
}

/**
 * 表格列定义
 */
export interface TableColumn<T> {
  header: string;
  width: number;
  accessor: (row: T) => string;
  color?: (value: string) => string;
}

/**
 * 打印格式化表格
 */
export function printTable<T>(columns: TableColumn<T>[], rows: T[]): void {
  if (rows.length === 0) {
    console.log(chalk.gray('  (空数据)'));
    return;
  }

  // 表头
  const headerLine = columns.map(col => {
    return chalk.bold.white(col.header.padEnd(col.width));
  }).join(' │ ');

  console.log(chalk.bold(`\n  ${headerLine}`));
  console.log(chalk.gray('  ' + columns.map(col => '─'.repeat(col.width)).join(' ── ')));

  // 数据行
  rows.forEach((row, rowIndex) => {
    const rowLine = columns.map(col => {
      let value = col.accessor(row);
      if (value.length > col.width) {
        value = value.substring(0, col.width - 2) + '..';
      }
      const cell = value.padEnd(col.width);
      return col.color ? col.color(cell) : chalk.white(cell);
    }).join(' │ ');

    const rowPrefix = rowIndex % 2 === 0 ? '  ' : '  ';
    console.log(`${rowPrefix}${rowLine}`);
  });
}

/**
 * 打印错误提示
 */
export function printError(message: string, details?: string): void {
  console.log(chalk.bold.red('\n✗ 错误'));
  console.log(chalk.red(`  ${message}`));

  if (details) {
    console.log(chalk.gray(`  详情: ${details}`));
  }
}

/**
 * 打印成功提示
 */
export function printSuccess(message: string): void {
  console.log(chalk.bold.green('\n✓ 成功'));
  console.log(chalk.green(`  ${message}`));
}

/**
 * 打印警告提示
 */
export function printWarning(message: string): void {
  console.log(chalk.bold.yellow('\n⚠ 警告'));
  console.log(chalk.yellow(`  ${message}`));
}

/**
 * 打印信息提示
 */
export function printInfo(message: string): void {
  console.log(chalk.bold.cyan('\nℹ 信息'));
  console.log(chalk.cyan(`  ${message}`));
}

/**
 * 打印分分隔线
 */
export function printDivider(): void {
  console.log(chalk.gray('\n────────────────────────────────────────────\n'));
}

/**
 * 打印空行
 */
export function printEmpty(): void {
  console.log('');
}

/**
 * 清除当前行
 */
export function clearLine(): void {
  process.stdout.write('\r' + ' '.repeat(80) + '\r');
}

/**
 * 打印带颜色的状态标签
 */
export function printStatusLabel(label: string, status: 'success' | 'error' | 'warning' | 'info'): void {
  const configs = {
    success: { color: chalk.green, icon: '✓' },
    error: { color: chalk.red, icon: '✗' },
    warning: { color: chalk.yellow, icon: '⚠' },
    info: { color: chalk.cyan, icon: 'ℹ' }
  };

  const config = configs[status];
  console.log(`  ${config.color.bold(config.icon)} ${label}`);
}

/**
 * 导出所有工具函数
 */
export const consoleUtils = {
  printBanner,
  printSummary,
  printViolation,
  printViolationsBrief,
  printProgress,
  printTable,
  printError,
  printSuccess,
  printWarning,
  printInfo,
  printDivider,
  printEmpty,
  clearLine,
  printStatusLabel,
  ProgressBar
};

export default consoleUtils;