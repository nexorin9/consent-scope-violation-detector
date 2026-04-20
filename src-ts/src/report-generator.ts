/**
 * HTML Report Generator
 * 读取 Python 引擎输出的 JSON 结果，填充 HTML 模板，生成可下载的 HTML 报告文件
 */

import * as fs from 'fs-extra';
import * as path from 'path';
import { DetectionResult } from '../types/result';

export interface ReportGeneratorOptions {
  inputFile: string;
  outputFile?: string;
  templateFile?: string;
}

/**
 * 获取默认模板路径
 */
function getDefaultTemplatePath(): string {
  // __dirname = dist/src/, project root = 3 levels up
  const projectRoot = path.resolve(__dirname, '../../..');
  return path.join(projectRoot, 'templates', 'report.html');
}

/**
 * 获取默认输出路径（带时间戳）
 */
function getDefaultOutputPath(): string {
  const timestamp = new Date().toISOString().slice(0, 19).replace(/[T:]/g, '-');
  const projectRoot = path.resolve(__dirname, '../../..');
  return path.join(projectRoot, `violation-report-${timestamp}.html`);
}

/**
 * 加载 HTML 模板
 */
export async function loadTemplate(templatePath?: string): Promise<string> {
  const templateFile = templatePath || getDefaultTemplatePath();
  if (!await fs.pathExists(templateFile)) {
    throw new Error(`HTML 模板文件不存在: ${templateFile}`);
  }
  return fs.readFile(templateFile, 'utf-8');
}

/**
 * 填充汇总数据（头部元数据）
 */
function populateSummary(template: string, data: DetectionResult): string {
  const sum = data.summary || {};
  const meta = data.metadata || {};

  let result = template;

  // 报告日期
  const detectionTime = sum.detection_time || meta.detected_at || new Date().toISOString();
  const dateStr = detectionTime.replace('T', ' ').slice(0, 16);
  result = result.replace(/id="report-date"[^>]*>([^<]*)<\/span>/g,
    `id="report-date"${matchAttr(template, 'report-date')}>${dateStr}</span>`);

  // 同意书数量
  result = result.replace(/(id="consent-count"[^>]*>)([^<]*)(<\/span>)/g,
    `$1${meta.consent_forms_count ?? sum.departments_involved?.length ?? 0}$3`);

  // 医嘱数量
  result = result.replace(/(id="order-count"[^>]*>)([^<]*)(<\/span>)/g,
    `$1${meta.orders_count ?? 0}$3`);

  // 规则数
  result = result.replace(/(id="rule-count"[^>]*>)([^<]*)(<\/span>)/g,
    `$1${meta.rules_count ?? 0}$3`);

  // 引擎版本
  result = result.replace(/(id="engine-version"[^>]*>)([^<]*)(<\/span>)/g,
    `$1v${meta.engine_version || '1.0'}$3`);

  return result;
}

/**
 * 简单辅助：获取标签上已有的属性（用于保留原有 class 等）
 */
function matchAttr(template: string, id: string): string {
  const match = template.match(new RegExp(`id="${id}"([^>]*)>`));
  return match ? match[1] : '';
}

/**
 * 注入 JavaScript 数据调用
 * 在 </body> 前注入 setReportData() 调用
 */
function injectDataScript(template: string, data: DetectionResult): string {
  const jsonData = JSON.stringify(data).replace(/'/g, "\\'");
  const script = `\n  <script>\n    // Auto-injected by report-generator\n    try {\n      const reportData = ${jsonData};\n      if (typeof setReportData === 'function') {\n        setReportData(reportData);\n      } else {\n        // 嵌入式数据注入（兼容无外部脚本情况）\n        window.reportData = reportData;\n      }\n    } catch (e) {\n      console.error('数据注入失败:', e);\n    }\n  </script>\n`;

  // 在 </body> 前插入
  const bodyCloseIdx = template.lastIndexOf('</body>');
  if (bodyCloseIdx === -1) {
    throw new Error('HTML 模板缺少 </body> 标签');
  }
  return template.slice(0, bodyCloseIdx) + script + template.slice(bodyCloseIdx);
}

/**
 * 生成完整报告
 */
export async function generateReport(
  inputFile: string,
  outputFile?: string,
  templateFile?: string
): Promise<string> {
  // 1. 读取输入 JSON
  if (!await fs.pathExists(inputFile)) {
    throw new Error(`检测结果文件不存在: ${inputFile}`);
  }
  const rawJson = await fs.readFile(inputFile, 'utf-8');
  let data: DetectionResult;
  try {
    data = JSON.parse(rawJson);
  } catch (e: any) {
    throw new Error(`JSON 解析失败: ${e.message}`);
  }

  // 2. 加载模板
  const template = await loadTemplate(templateFile);

  // 3. 填充静态数据（头部标签内容）
  const filled = populateSummary(template, data);

  // 4. 注入 JS 数据调用
  const finalHtml = injectDataScript(filled, data);

  // 5. 确定输出路径
  const output = outputFile || getDefaultOutputPath();

  // 6. 写入文件
  await fs.writeFile(output, finalHtml, 'utf-8');

  return output;
}

/**
 * 获取报告路径（带时间戳）
 */
export function getReportPath(customPath?: string): string {
  if (customPath) return customPath;
  return getDefaultOutputPath();
}

/**
 * 验证报告数据完整性
 */
export function validateReportData(data: any): data is DetectionResult {
  if (!data || typeof data !== 'object') return false;
  if (!data.summary || typeof data.summary !== 'object') return false;
  if (typeof data.summary.total_violations !== 'number') return false;
  return true;
}

/**
 * 生成空报告（无违规时）
 */
export async function generateEmptyReport(
  outputFile: string,
  templateFile?: string
): Promise<string> {
  const template = await loadTemplate(templateFile);

  const emptyData: DetectionResult = {
    summary: {
      total_violations: 0,
      high_severity_count: 0,
      medium_severity_count: 0,
      low_severity_count: 0,
      departments_involved: [],
      patients_affected: 0,
      violation_types: {},
      detection_time: new Date().toISOString()
    },
    violations: [],
    patients: [],
    departments: [],
    severities: [],
    suggestions: [],
    metadata: {
      consent_forms_count: 0,
      orders_count: 0,
      rules_count: 0,
      detected_at: new Date().toISOString(),
      engine_version: '1.0'
    }
  };

  const filled = populateSummary(template, emptyData);
  const finalHtml = injectDataScript(filled, emptyData);
  await fs.writeFile(outputFile, finalHtml, 'utf-8');
  return outputFile;
}
