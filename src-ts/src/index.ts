#!/usr/bin/env node
/**
 * consent-scope-violation-detector CLI
 * TypeScript/Node.js entry point for the consent violation detection system
 */

import { Command } from 'commander';
import { detectCommand } from './commands/detect';
import { reportCommand } from './commands/report';
import { serveCommand } from './commands/serve';
import { validateCommand } from './commands/validate';

const program = new Command();

program
  .name('consent-detect')
  .description('知情同意书合规范围实时比对与矛盾检测系统')
  .version('1.0.0');

program
  .command('detect')
  .description('执行违规检测')
  .option('-c, --consent <file>', '同意书数据文件 (JSON)')
  .option('-O, --orders <file>', '医嘱数据文件 (JSON)')
  .option('-f, --format <format>', '输出格式 (json|csv|html)', 'json')
  .option('-o, --output <file>', '输出文件路径')
  .option('-v, --verbose', '详细输出')
  .option('-e, --examples', '使用内置示例数据运行检测')
  .option('-q, --quiet', '安静模式，减少输出')
  .option('-j, --json', '输出纯JSON（等同于 --format json --output）')
  .action(detectCommand);

program
  .command('report')
  .description('生成HTML可视化报告')
  .requiredOption('-i, --input <file>', '检测结果JSON文件')
  .option('-o, --output <file>', '输出HTML文件路径')
  .option('-t, --template <file>', 'HTML模板路径')
  .action(reportCommand);

program
  .command('serve')
  .description('启动Web服务器预览报告')
  .option('-p, --port <port>', '端口号', '3000')
  .option('-d, --dir <directory>', '报告目录', './reports')
  .action(serveCommand);

program
  .command('validate')
  .description('验证输入数据格式')
  .requiredOption('-c, --consent <file>', '同意书数据文件 (JSON)')
  .requiredOption('-o, --orders <file>', '医嘱数据文件 (JSON)')
  .action(validateCommand);

program.parse(process.argv);
