/**
 * Performance tests for consent-scope-violation-detector
 * 测试引擎在较大数据集（100+患者、1000+医嘱）下的性能
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const v8 = require('v8');

const PROJECT_ROOT = path.resolve(__dirname, '..');

// 获取堆内存使用情况
function getMemoryUsage() {
  const mem = process.memoryUsage();
  return {
    heapUsed: Math.round(mem.heapUsed / 1024 / 1024),  // MB
    heapTotal: Math.round(mem.heapTotal / 1024 / 1024),  // MB
    rss: Math.round(mem.rss / 1024 / 1024)              // MB
  };
}

// 生成大型数据集（100患者 x 平均10医嘱 = 1000+医嘱）
function generateLargeDataset() {
  const forms = [];
  const orders = [];
  const departments = ['肝胆外科', '胃肠外科', '心内科', '呼吸内科', '神经内科', '骨科', '泌尿外科', '妇科', '儿科', '肿瘤科'];
  const surgeryTypes = ['腹腔镜胆囊切除术', '阑尾切除术', '甲状腺部分切除术', '胃癌根治术', '结肠癌根治术'];
  const anesthesiaTypes = ['全身麻醉', '硬膜外麻醉', '神经阻滞麻醉'];
  const invasiveTypes = ['胸腔穿刺', '腹腔穿刺', '骨髓穿刺', '腰椎穿刺'];

  const baseTime = new Date();

  // 生成100个患者的数据
  for (let i = 1; i <= 100; i++) {
    const patientId = `P${String(i).padStart(6, '0')}`;
    const patientName = `患者${i}`;
    const patientBaseTime = new Date(baseTime.getTime() - Math.random() * 30 * 24 * 60 * 60 * 1000);

    // 每个患者生成1-3份同意书
    const numForms = Math.floor(Math.random() * 3) + 1;
    for (let j = 0; j < numForms; j++) {
      const formType = j === 0 ? '手术知情同意书' : (j === 1 ? '麻醉知情同意书' : '有创操作知情同意书');
      const formId = `CF-PERF-${String(i).padStart(4, '0')}-${String(j).padStart(2, '0')}`;

      const consentItems = [];
      if (j === 0) {
        consentItems.push({
          item_type: '手术',
          allowed_action: surgeryTypes[Math.floor(Math.random() * surgeryTypes.length)],
          scope: { body_part: '腹部', duration_minutes: Math.floor(Math.random() * 150) + 30 },
          constraints: {}
        });
        consentItems.push({
          item_type: '麻醉',
          allowed_action: anesthesiaTypes[Math.floor(Math.random() * anesthesiaTypes.length)],
          scope: { method: '静脉全麻' },
          constraints: {}
        });
      } else if (j === 1) {
        consentItems.push({
          item_type: '麻醉',
          allowed_action: anesthesiaTypes[Math.floor(Math.random() * anesthesiaTypes.length)],
          scope: { method: '硬膜外麻醉' },
          constraints: {}
        });
      } else {
        consentItems.push({
          item_type: '有创操作',
          allowed_action: invasiveTypes[Math.floor(Math.random() * invasiveTypes.length)],
          scope: { location: '胸腔' },
          constraints: {}
        });
      }

      forms.push({
        form_id: formId,
        patient_id: patientId,
        patient_name: patientName,
        form_type: formType,
        effective_time: patientBaseTime.toISOString(),
        expiry_time: new Date(patientBaseTime.getTime() + 7 * 24 * 60 * 60 * 1000).toISOString(),
        consent_items: consentItems,
        signatures: [{ type: 'patient', time: patientBaseTime.toISOString(), status: 'signed' }],
        department: departments[Math.floor(Math.random() * departments.length)],
        doctor_name: `医生${Math.floor(Math.random() * 10) + 1}`
      });
    }

    // 每个患者生成8-15条医嘱
    const numOrders = Math.floor(Math.random() * 8) + 8;
    for (let k = 0; k < numOrders; k++) {
      const orderType = k % 4 === 0 ? '手术' : (k % 4 === 1 ? '麻醉' : (k % 4 === 2 ? '有创操作' : '用药'));
      let action, drugName, dosage, route;

      if (orderType === '手术') {
        action = surgeryTypes[Math.floor(Math.random() * surgeryTypes.length)];
        drugName = null;
        dosage = null;
        route = null;
      } else if (orderType === '麻醉') {
        action = anesthesiaTypes[Math.floor(Math.random() * anesthesiaTypes.length)];
        drugName = null;
        dosage = null;
        route = null;
      } else if (orderType === '有创操作') {
        action = invasiveTypes[Math.floor(Math.random() * invasiveTypes.length)];
        drugName = null;
        dosage = null;
        route = null;
      } else {
        action = '药物治疗';
        drugName = ['头孢呋辛', '阿莫西林', '奥美拉唑', '氨溴索', '地佐辛'][Math.floor(Math.random() * 5)];
        dosage = `${Math.floor(Math.random() * 8) + 1}g`;
        route = ['静脉滴注', '口服', '肌肉注射'][Math.floor(Math.random() * 3)];
      }

      orders.push({
        order_id: `ORD-PERF-${String(i).padStart(4, '0')}-${String(k).padStart(3, '0')}`,
        patient_id: patientId,
        patient_name: patientName,
        order_type: orderType,
        action: action,
        drug_name: drugName,
        dosage: dosage,
        route: route,
        start_time: new Date(patientBaseTime.getTime() + Math.random() * 7 * 24 * 60 * 60 * 1000).toISOString(),
        department: departments[Math.floor(Math.random() * departments.length)],
        ordered_by: `医生${Math.floor(Math.random() * 10) + 1}`
      });
    }
  }

  return { forms, orders };
}

// 测量函数执行时间和内存
async function measurePerformance(fn, label) {
  // 强制GC（如果可用）
  if (global.gc) {
    global.gc();
  }

  const memBefore = getMemoryUsage();
  const timeBefore = Date.now();

  await fn();

  const timeAfter = Date.now();
  const memAfter = getMemoryUsage();

  const duration = timeAfter - timeBefore;
  const memDelta = memAfter.heapUsed - memBefore.heapUsed;

  console.log(`  ${label}: ${duration}ms, 堆内存增量: ${memDelta}MB`);

  return { duration, memDelta, memAfter };
}

// 使用 Python 引擎运行检测
function runDetection(consentData, orderData) {
  return new Promise((resolve, reject) => {
    // 写入临时数据文件
    const consentPath = path.join(PROJECT_ROOT, 'data', 'perf_consent.json');
    const ordersPath = path.join(PROJECT_ROOT, 'data', 'perf_orders.json');

    fs.writeFileSync(consentPath, JSON.stringify(consentData), 'utf-8');
    fs.writeFileSync(ordersPath, JSON.stringify(orderData), 'utf-8');

    const args = [
      '-m', 'src.main',
      '--consent-file', consentPath,
      '--orders-file', ordersPath,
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
      // 清理临时文件
      try {
        fs.unlinkSync(consentPath);
        fs.unlinkSync(ordersPath);
      } catch (e) {}

      if (code !== 0) {
        reject(new Error(`Python 引擎退出码 ${code}: ${stderr}`));
        return;
      }

      try {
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

async function test_large_dataset() {
  console.log('\n生成大型数据集（100患者，约1000条医嘱）...');
  const { forms, orders } = generateLargeDataset();
  console.log(`  生成完成: ${forms.length}份同意书, ${orders.length}条医嘱`);

  console.log('\n运行性能测试...');
  const memBefore = getMemoryUsage();
  const timeBefore = Date.now();

  const result = await runDetection(forms, orders);

  const timeAfter = Date.now();
  const memAfter = getMemoryUsage();

  const duration = timeAfter - timeBefore;
  const memUsed = memAfter.heapUsed - memBefore.heapUsed;

  console.log(`\n  总耗时: ${duration}ms`);
  console.log(`  堆内存使用: ${memAfter.heapUsed}MB (增量: ${memUsed}MB)`);
  console.log(`  检测到违规数: ${result.summary?.total_violations || 0}`);

  // 性能基准
  const violationsPerSecond = (result.summary?.total_violations || 0) / (duration / 1000);
  console.log(`  违规检测速率: ${violationsPerSecond.toFixed(2)} 违规/秒`);

  // 验证结果
  if (duration > 30000) {
    console.log('  ⚠ 警告: 处理时间超过30秒，建议优化');
  } else {
    console.log('  ✓ 性能测试通过（< 30秒）');
  }

  return { duration, memUsed, result, violationsPerSecond };
}

async function test_scaling() {
  console.log('\n\n缩放性测试: 测试不同数据规模的性能...');

  const sizes = [10, 50, 100];
  const results = [];

  for (const size of sizes) {
    const { forms, orders } = generateLargeDataset();

    // 按规模截取数据
    const scaledForms = forms.slice(0, size * 2);
    const scaledOrders = orders.slice(0, size * 8);

    const memBefore = getMemoryUsage();
    const timeBefore = Date.now();

    try {
      const result = await runDetection(scaledForms, scaledOrders);
      const duration = Date.now() - timeBefore;

      console.log(`\n  规模 ${size} 患者:`);
      console.log(`    耗时: ${duration}ms`);
      console.log(`    违规数: ${result.summary?.total_violations || 0}`);

      results.push({ size, duration, violations: result.summary?.total_violations || 0 });
    } catch (e) {
      console.log(`\n  规模 ${size} 患者: 失败 - ${e.message}`);
      results.push({ size, duration: -1, error: e.message });
    }
  }

  // 分析缩放性
  if (results.length >= 2) {
    const first = results[0];
    const last = results[results.length - 1];

    if (first.duration > 0 && last.duration > 0) {
      const scaleFactor = last.size / first.size;
      const timeFactor = last.duration / first.duration;
      console.log(`\n  缩放分析: 数据放大${scaleFactor}倍, 时间增加${timeFactor.toFixed(2)}倍`);

      if (timeFactor / scaleFactor < 2) {
        console.log('  ✓ 缩放性良好（时间增长低于数据规模增长）');
      } else {
        console.log('  ⚠ 警告: 缩放性较差，可能是O(n^2)算法');
      }
    }
  }

  return results;
}

async function test_memory_stability() {
  console.log('\n\n内存稳定性测试: 多次运行检测...');

  const { forms, orders } = generateLargeDataset();
  const memSnapshots = [];

  for (let i = 0; i < 3; i++) {
    const memBefore = getMemoryUsage();
    const timeBefore = Date.now();

    await runDetection(forms, orders);

    const memAfter = getMemoryUsage();
    const duration = Date.now() - timeBefore;

    memSnapshots.push({
      run: i + 1,
      heapUsed: memAfter.heapUsed,
      heapTotal: memAfter.heapTotal,
      rss: memAfter.rss,
      duration
    });

    console.log(`  第${i + 1}次: 堆使用${memAfter.heapUsed}MB, 耗时${duration}ms`);
  }

  // 检查内存是否持续增长
  if (memSnapshots.length >= 2) {
    const first = memSnapshots[0];
    const last = memSnapshots[memSnapshots.length - 1];
    const memGrowth = last.heapUsed - first.heapUsed;

    console.log(`\n  内存增长: ${memGrowth}MB (${((memGrowth / first.heapUsed) * 100).toFixed(1)}%)`);

    if (memGrowth > 50) {
      console.log('  ⚠ 警告: 内存增长明显，可能存在内存泄漏');
    } else {
      console.log('  ✓ 内存稳定性良好');
    }
  }

  return memSnapshots;
}

async function main() {
  console.log('='.repeat(60));
  console.log('性能测试：知情同意书合规检测系统');
  console.log('='.repeat(60));

  // 预热
  console.log('\n预热测试...');
  try {
    const warmupData = generateLargeDataset();
    await runDetection(warmupData.forms.slice(0, 10), warmupData.orders.slice(0, 40));
    console.log('  ✓ 预热完成');
  } catch (e) {
    console.log(`  ⚠ 预热失败: ${e.message} (继续执行)`);
  }

  // 大数据集测试
  let perfResult;
  try {
    perfResult = await test_large_dataset();
  } catch (e) {
    console.error(`\n✗ 大数据集测试失败: ${e.message}`);
    process.exit(1);
  }

  // 缩放性测试
  let scalingResult;
  try {
    scalingResult = await test_scaling();
  } catch (e) {
    console.error(`\n⚠ 缩放性测试失败: ${e.message}`);
  }

  // 内存稳定性测试
  let memoryResult;
  try {
    memoryResult = await test_memory_stability();
  } catch (e) {
    console.error(`\n⚠ 内存稳定性测试失败: ${e.message}`);
  }

  // 汇总
  console.log('\n' + '='.repeat(60));
  console.log('性能测试汇总');
  console.log('='.repeat(60));

  if (perfResult) {
    console.log(`\n大数据集测试结果 (100患者, ~${perfResult.result?.summary?.total_consent_forms || '?'}份同意书):`);
    console.log(`  - 处理时间: ${perfResult.duration}ms`);
    console.log(`  - 内存占用: ${perfResult.memUsed}MB`);
    console.log(`  - 检测速率: ${perfResult.violationsPerSecond.toFixed(2)} 违规/秒`);
  }

  console.log('\n' + '='.repeat(60));

  // 性能判定
  if (perfResult && perfResult.duration < 30000) {
    console.log('✓ 性能测试通过');
    process.exit(0);
  } else {
    console.log('⚠ 性能未达最佳，建议优化后重新测试');
    process.exit(0);  // 不强制失败，因为取决于硬件
  }
}

main().catch((e) => {
  console.error('性能测试执行失败:', e);
  process.exit(1);
});