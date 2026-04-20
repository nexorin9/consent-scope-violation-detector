/**
 * detect command - Execute violation detection
 */

import { Command } from 'commander';
import * as path from 'path';
import * as fs from 'fs-extra';
import { runPythonEngine } from '../python-bridge';
import { validateConsentFormDetailed } from '../validators/consent-validator';
import { validateOrderDetailed } from '../validators/order-validator';

export async function detectCommand(options: {
  consent: string;
  orders: string;
  format: string;
  output?: string;
  verbose?: boolean;
  examples?: boolean;
  quiet?: boolean;
  json?: boolean;
}): Promise<void> {
  const { consent, orders, format, output, verbose, examples, quiet, json } = options;

  // Handle --json shorthand: output JSON to stdout
  const actualFormat = json ? 'json' : format;
  const actualOutput = json ? undefined : output;

  // If --examples is specified, use built-in sample data
  if (examples) {
    // __dirname is src-ts/dist/src/commands, need 4 levels up to project root
    const projectRoot = path.join(__dirname, '..', '..', '..', '..');
    const sampleConsent = path.join(projectRoot, 'data', 'sample_consent_forms.json');
    const sampleOrders = path.join(projectRoot, 'data', 'sample_orders.json');

    if (!quiet) {
      console.log('使用内置示例数据...');
      if (verbose) {
        console.log(`示例同意书: ${sampleConsent}`);
        console.log(`示例医嘱: ${sampleOrders}`);
      }
    }

    // Override consent and orders with sample data paths
    return detectWithFiles(sampleConsent, sampleOrders, actualFormat, actualOutput, !!quiet, !!verbose);
  }

  // Validate that both files are provided when --examples is not used
  if (!consent || !orders) {
    console.error('错误: 请指定 --consent 和 --orders 文件，或使用 --examples',);
    console.error('\n使用 --help 查看更多帮助信息');
    process.exit(1);
  }

  // Validate input files exist
  if (!fs.existsSync(consent)) {
    console.error(`错误: 同意书文件不存在: ${consent}`);
    process.exit(1);
  }
  if (!fs.existsSync(orders)) {
    console.error(`错误: 医嘱文件不存在: ${orders}`);
    process.exit(1);
  }

  return detectWithFiles(consent, orders, actualFormat, actualOutput, !!quiet, !!verbose);
}

async function detectWithFiles(
  consentFile: string,
  ordersFile: string,
  format: string,
  outputFile: string | undefined,
  quiet: boolean,
  verbose: boolean
): Promise<void> {

  // Validate consent data
  try {
    const consentData = await fs.readJson(consentFile);
    const consentResult = validateConsentFormDetailed(consentData);
    if (!consentResult.valid) {
      console.error('✗ 同意书数据格式错误:');
      consentResult.formatted.forEach(err => console.error(`  - ${err}`));
      process.exit(1);
    }
    if (verbose) console.log('✓ 同意书数据格式验证通过');
  } catch (error) {
    console.error(`错误: 无法读取同意书文件: ${error}`);
    process.exit(1);
  }

  // Validate orders data
  try {
    const ordersData = await fs.readJson(ordersFile);
    const ordersResult = validateOrderDetailed(ordersData);
    if (!ordersResult.valid) {
      console.error('✗ 医嘱数据格式错误:');
      ordersResult.formatted.forEach(err => console.error(`  - ${err}`));
      process.exit(1);
    }
    if (verbose) console.log('✓ 医嘱数据格式验证通过');
  } catch (error) {
    console.error(`错误: 无法读取医嘱文件: ${error}`);
    process.exit(1);
  }

  try {
    if (verbose) console.log('正在调用Python检测引擎...');

    const result = await runPythonEngine({
      consentFile: consentFile,
      ordersFile: ordersFile,
      outputFormat: format,
      verbose: verbose || false
    });

    if (outputFile) {
      await fs.writeFile(outputFile, JSON.stringify(result, null, 2), 'utf-8');
      if (!quiet) console.log(`检测结果已保存到: ${outputFile}`);
    } else {
      if (!quiet) {
        console.log(JSON.stringify(result, null, 2));
      }
    }

    if (verbose) console.log('检测完成!');
  } catch (error) {
    console.error('检测失败:', error);
    process.exit(1);
  }
}
