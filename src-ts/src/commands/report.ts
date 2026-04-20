/**
 * report command - Generate HTML visual report
 */

import { Command } from 'commander';
import * as path from 'path';
import * as fs from 'fs-extra';
import { generateReport } from '../report-generator';

export async function reportCommand(options: {
  input: string;
  output?: string;
  template?: string;
}): Promise<void> {
  const { input, output, template } = options;

  if (!fs.existsSync(input)) {
    console.error(`错误: 检测结果文件不存在: ${input}`);
    process.exit(1);
  }

  try {
    console.log('正在生成HTML报告...');
    const reportPath = await generateReport(input, output, template);
    console.log(`HTML报告已生成: ${reportPath}`);
  } catch (error) {
    console.error('报告生成失败:', error);
    process.exit(1);
  }
}
