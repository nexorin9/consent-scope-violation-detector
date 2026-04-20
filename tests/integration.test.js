/**
 * Integration tests for consent-scope-violation-detector
 * 验证完整流程：加载示例数据 → Python 引擎检测 → Node.js 解析结果 → HTML 报告生成
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const PROJECT_ROOT = path.resolve(__dirname, '..');
const DATA_DIR = path.join(PROJECT_ROOT, 'data');
const TEMPLATE_PATH = path.join(PROJECT_ROOT, 'templates', 'report.html');

// 使用内置示例数据运行 Python 检测引擎
function runPythonEngine() {
  return new Promise((resolve, reject) => {
    const args = [
      '-m', 'src.main',
      '--examples',
      '--format', 'json'
    ];

    const proc = spawn('python', args, {
      cwd: PROJECT_ROOT,
      shell: true,
      env: { ...process.env, PYTHONPATH: path.join(PROJECT_ROOT, 'src') }
    });

    let stdout = '';
    let stderr = '';

    proc.stdout?.on('data', (data) => { stdout += data.toString(); });
    proc.stderr?.on('data', (data) => { stderr += data.toString(); });

    proc.on('error', (err) => reject(new Error(`Python 进程启动失败: ${err.message}`)));
    proc.on('close', (code) => {
      if (code !== 0) {
        reject(new Error(`Python 引擎退出码 ${code}: ${stderr}`));
        return;
      }

      try {
        // 提取 JSON
        const jsonMatch = stdout.match(/\{[\s\S]*"summary"[\s\S]*\}/);
        if (jsonMatch) {
          resolve(JSON.parse(jsonMatch[0]));
        } else {
          resolve(JSON.parse(stdout.trim()));
        }
      } catch (e) {
        reject(new Error(`JSON 解析失败: ${e.message}`));
      }
    });
  });
}

// 生成 HTML 报告
async function generateHtmlReport(data, outputPath) {
  const template = await fs.promises.readFile(TEMPLATE_PATH, 'utf-8');
  const jsonData = JSON.stringify(data).replace(/'/g, "\\'");
  const script = `\n  <script>\n    const reportData = ${jsonData};\n    window.reportData = reportData;\n  </script>\n`;
  const filled = template.replace('</body>', script + '</body>');
  await fs.promises.writeFile(outputPath, filled, 'utf-8');
}

async function test_full_pipeline() {
  console.log('测试完整流程...');

  // 1. 运行 Python 引擎
  const result = await runPythonEngine();

  // 2. 验证结果结构
  if (!result.summary || typeof result.summary.total_violations !== 'number') {
    throw new Error('检测结果缺少 summary 或 total_violations 不是数字');
  }

  console.log(`  ✓ Python 引擎运行成功，发现 ${result.summary.total_violations} 条违规`);

  // 3. 生成 HTML 报告
  const reportPath = path.join(PROJECT_ROOT, 'test-report.html');
  await generateHtmlReport(result, reportPath);

  if (!fs.existsSync(reportPath)) {
    throw new Error('HTML 报告生成失败');
  }

  console.log(`  ✓ HTML 报告生成成功: ${reportPath}`);

  // 4. 清理测试报告
  await fs.promises.unlink(reportPath);
  console.log('  ✓ 测试报告已清理');
}

async function test_consent_parsing() {
  console.log('测试同意书解析...');

  // 加载示例同意书
  const consentFile = path.join(DATA_DIR, 'sample_consent_forms.json');
  const data = JSON.parse(await fs.promises.readFile(consentFile, 'utf-8'));

  if (!Array.isArray(data)) {
    throw new Error('同意书数据不是数组');
  }

  if (data.length === 0) {
    throw new Error('同意书数据为空');
  }

  // 验证同意书结构
  const firstForm = data[0];
  if (!firstForm.form_id || !firstForm.patient_id) {
    throw new Error('同意书缺少必要字段 form_id 或 patient_id');
  }

  console.log(`  ✓ 成功加载 ${data.length} 份同意书`);
}

async function test_violation_detection() {
  console.log('测试违规检测...');

  const result = await runPythonEngine();

  // 检查违规类型
  const { violation_types } = result.summary;
  if (!violation_types || typeof violation_types !== 'object') {
    throw new Error('检测结果缺少 violation_types');
  }

  const totalTypes = Object.keys(violation_types).length;
  if (totalTypes === 0) {
    throw new Error('未检测到任何违规类型');
  }

  console.log(`  ✓ 违规检测正常，发现 ${totalTypes} 种违规类型`);
}

async function test_report_generation() {
  console.log('测试报告生成...');

  const result = await runPythonEngine();
  const reportPath = path.join(PROJECT_ROOT, 'test-integration-report.html');

  await generateHtmlReport(result, reportPath);

  const stat = await fs.promises.stat(reportPath);
  if (stat.size < 100) {
    throw new Error('生成的报告文件过小');
  }

  console.log(`  ✓ 报告生成正常，文件大小 ${stat.size} 字节`);

  await fs.promises.unlink(reportPath);
}

async function main() {
  console.log('='.repeat(50));
  console.log('集成测试：知情同意书合规检测系统');
  console.log('='.repeat(50));

  const tests = [
    test_full_pipeline,
    test_consent_parsing,
    test_violation_detection,
    test_report_generation
  ];

  let passed = 0;
  let failed = 0;

  for (const test of tests) {
    try {
      await test();
      passed++;
    } catch (e) {
      console.error(`  ✗ 测试失败: ${e.message}`);
      failed++;
    }
  }

  console.log('='.repeat(50));
  console.log(`测试结果: ${passed} 通过, ${failed} 失败`);
  console.log('='.repeat(50));

  process.exit(failed > 0 ? 1 : 0);
}

main().catch((e) => {
  console.error('测试执行失败:', e);
  process.exit(1);
});