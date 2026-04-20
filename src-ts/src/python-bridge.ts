/**
 * Python-Node.js Bridge
 * 通过子进程调用 Python 引擎，解析 JSON 结果返回给 TypeScript 层
 */

import { spawn, ChildProcess } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';
import { DetectionResult } from '../types/result';

export interface PythonBridgeOptions {
  consentFile: string;
  ordersFile: string;
  outputFormat?: string;
  verbose?: boolean;
}

export interface BridgeError {
  code: number;
  message: string;
  stderr: string;
}

export interface StreamOutput {
  stdout: string;
  stderr: string;
}

/**
 * 运行 Python 引擎
 */
export async function runPythonEngine(options: PythonBridgeOptions): Promise<DetectionResult> {
  return new Promise((resolve, reject) => {
    const projectRoot = path.resolve(__dirname, '../../../');
    const srcDir = path.join(projectRoot, 'src');
    const consentPath = path.resolve(projectRoot, options.consentFile);
    const ordersPath = path.resolve(projectRoot, options.ordersFile);

    // 检查文件是否存在
    if (!fs.existsSync(consentPath)) {
      reject({
        code: 1,
        message: `同意书文件不存在: ${consentPath}`,
        stderr: ''
      } as BridgeError);
      return;
    }

    if (!fs.existsSync(ordersPath)) {
      reject({
        code: 1,
        message: `医嘱文件不存在: ${ordersPath}`,
        stderr: ''
      } as BridgeError);
      return;
    }

    const pythonPath = `${srcDir}${path.delimiter}${process.env.PYTHONPATH || ''}`;

    const args = [
      '-m', 'src.main',
      '--consent-file', consentPath,
      '--orders-file', ordersPath,
      '--format', options.outputFormat || 'json'
    ];

    if (options.verbose) {
      args.push('--verbose');
    }

    if (options.verbose) {
      console.log(`[Python Bridge] 启动 Python 引擎...`);
      console.log(`[Python Bridge] 工作目录: ${projectRoot}`);
      console.log(`[Python Bridge] 命令: python ${args.join(' ')}`);
      console.log(`[Python Bridge] PYTHONPATH: ${pythonPath}`);
    }

    let stdout = '';
    let stderr = '';
    let childProcess: ChildProcess;

    try {
      childProcess = spawn('python', args, {
        cwd: projectRoot,
        shell: true,
        env: { ...process.env, PYTHONPATH: pythonPath }
      });
    } catch (error: any) {
      reject({
        code: 1,
        message: `无法启动 Python 进程: ${error.message}`,
        stderr: ''
      } as BridgeError);
      return;
    }

    childProcess.stdout?.on('data', (data: Buffer) => {
      const text = data.toString();
      if (options.verbose) {
        console.log(`[Python stdout] ${text.substring(0, 200)}`);
      }
      stdout += text;
    });

    childProcess.stderr?.on('data', (data: Buffer) => {
      const text = data.toString();
      if (options.verbose) {
        console.error(`[Python stderr] ${text}`);
      }
      stderr += text;
    });

    childProcess.on('error', (error: Error) => {
      if (options.verbose) {
        console.error(`[Python Bridge] 进程错误: ${error.message}`);
      }
      reject({
        code: 1,
        message: `Python 进程启动失败: ${error.message}`,
        stderr: stderr
      } as BridgeError);
    });

    childProcess.on('close', (code: number | null) => {
      if (options.verbose) {
        console.log(`[Python Bridge] 进程退出，代码: ${code}`);
      }

      if (code !== 0) {
        reject({
          code: code || 1,
          message: `Python 引擎执行失败 (退出码: ${code})`,
          stderr: stderr
        } as BridgeError);
        return;
      }

      // 解析 JSON 输出
      try {
        // 提取 JSON 部分（跳过 banner 和其他文本输出）
        const jsonMatch = stdout.match(/\{[\s\S]*"summary"[\s\S]*\}/);
        if (!jsonMatch) {
          // 尝试整体解析
          const trimmed = stdout.trim();
          const result = JSON.parse(trimmed);
          resolve(result);
        } else {
          const result = JSON.parse(jsonMatch[0]);
          resolve(result);
        }
      } catch (error: any) {
        if (options.verbose) {
          console.error(`[Python Bridge] JSON 解析失败: ${error.message}`);
          console.error(`[Python Bridge] stdout: ${stdout.substring(0, 500)}`);
        }
        reject({
          code: 1,
          message: `JSON 解析失败: ${error.message}`,
          stderr: stderr
        } as BridgeError);
      }
    });
  });
}

/**
 * 解析 Python 输出的 JSON 字符串
 */
export function parseJsonOutput(output: string): DetectionResult | null {
  try {
    // 提取 JSON 对象
    const jsonMatch = output.match(/\{[\s\S]*"summary"[\s\S]*\}/);
    if (jsonMatch) {
      return JSON.parse(jsonMatch[0]);
    }

    // 尝试整体解析
    const trimmed = output.trim();
    if (trimmed.startsWith('{') && trimmed.endsWith('}')) {
      return JSON.parse(trimmed);
    }

    return null;
  } catch {
    return null;
  }
}

/**
 * 处理 Python 错误
 */
export function handlePythonError(error: BridgeError): string {
  if (error.message.includes('文件不存在')) {
    return `数据文件错误: ${error.message}`;
  }
  if (error.message.includes('JSON 解析失败')) {
    return `引擎输出解析错误: ${error.message}`;
  }
  if (error.stderr) {
    // 提取关键错误信息
    const lines = error.stderr.split('\n').filter(line => line.trim());
    if (lines.length > 0) {
      return `Python 错误: ${lines[lines.length - 1]}`;
    }
  }
  return `引擎执行失败: ${error.message}`;
}

/**
 * 流式处理长输出（用于进度显示）
 */
export async function streamOutput(
  options: PythonBridgeOptions,
  onProgress: (line: string) => void
): Promise<DetectionResult> {
  return new Promise((resolve, reject) => {
    const projectRoot = path.resolve(__dirname, '../../../');
    const srcDir = path.join(projectRoot, 'src');
    const consentPath = path.resolve(projectRoot, options.consentFile);
    const ordersPath = path.resolve(projectRoot, options.ordersFile);
    const pythonPath = `${srcDir}${path.delimiter}${process.env.PYTHONPATH || ''}`;

    const args = [
      '-m', 'src.main',
      '--consent-file', consentPath,
      '--orders-file', ordersPath,
      '--format', options.outputFormat || 'json',
      '--verbose'
    ];

    const childProcess = spawn('python', args, {
      cwd: projectRoot,
      shell: true,
      env: { ...process.env, PYTHONPATH: pythonPath }
    });

    let stdout = '';
    let stderr = '';

    childProcess.stdout?.on('data', (data: Buffer) => {
      const text = data.toString();
      stdout += text;

      // 逐行处理输出
      const lines = text.split('\n');
      for (const line of lines) {
        if (line.trim()) {
          onProgress(line);
        }
      }
    });

    childProcess.stderr?.on('data', (data: Buffer) => {
      stderr += data.toString();
    });

    childProcess.on('error', (error: Error) => {
      reject({
        code: 1,
        message: `进程启动失败: ${error.message}`,
        stderr: ''
      } as BridgeError);
    });

    childProcess.on('close', (code: number | null) => {
      if (code !== 0) {
        reject({
          code: code || 1,
          message: `引擎执行失败 (退出码: ${code})`,
          stderr: stderr
        } as BridgeError);
        return;
      }

      const result = parseJsonOutput(stdout);
      if (result) {
        resolve(result);
      } else {
        reject({
          code: 1,
          message: '无法解析引擎输出',
          stderr: stderr
        } as BridgeError);
      }
    });
  });
}

/**
 * 验证 Python 环境
 */
export async function validatePythonEnvironment(): Promise<{ valid: boolean; version: string }> {
  return new Promise((resolve) => {
    const childProcess = spawn('python', ['--version'], { shell: true });

    let stdout = '';
    let stderr = '';

    childProcess.stdout?.on('data', (data: Buffer) => {
      stdout += data.toString();
    });

    childProcess.stderr?.on('data', (data: Buffer) => {
      stderr += data.toString();
    });

    childProcess.on('close', (code: number | null) => {
      if (code === 0) {
        resolve({ valid: true, version: stdout.trim() });
      } else {
        resolve({ valid: false, version: '' });
      }
    });

    childProcess.on('error', () => {
      resolve({ valid: false, version: '' });
    });
  });
}