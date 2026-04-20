import * as fs from 'fs';
import * as path from 'path';
import * as yaml from 'js-yaml';

export interface SeverityThreshold {
  high: number;
  medium: number;
  low: number;
}

export interface RuleConfig {
  id: string;
  name: string;
  description: string;
  enabled: boolean;
  severity: 'high' | 'medium' | 'low';
  conditions: Record<string, any>;
}

export interface OutputFormat {
  type: 'json' | 'csv' | 'html';
  path: string;
  includeTimestamp: boolean;
}

export interface Config {
  version: string;
  rules: RuleConfig[];
  severityThresholds: SeverityThreshold;
  output: OutputFormat;
  pythonEngine: {
    path: string;
    timeout: number;
  };
  logLevel: 'debug' | 'info' | 'warn' | 'error';
}

const DEFAULT_CONFIG: Config = {
  version: '1.0.0',
  rules: [
    {
      id: 'scope_violation',
      name: '操作范围违规',
      description: '医嘱操作超出同意书授权范围',
      enabled: true,
      severity: 'high',
      conditions: {
        checkScope: true,
        allowedActions: ['手术', '麻醉', '有创操作', '检查', '治疗', '用药']
      }
    },
    {
      id: 'time_window_violation',
      name: '时间窗口违规',
      description: '医嘱时间超出同意书有效期',
      enabled: true,
      severity: 'high',
      conditions: {
        checkTimeWindow: true,
        gracePeriodHours: 0
      }
    },
    {
      id: 'route_violation',
      name: '给药途径违规',
      description: '给药途径与同意书授权不符',
      enabled: true,
      severity: 'medium',
      conditions: {
        checkRoute: true
      }
    },
    {
      id: 'dosage_violation',
      name: '剂量违规',
      description: '用药剂量超出同意范围',
      enabled: true,
      severity: 'medium',
      conditions: {
        checkDosage: true,
        tolerancePercent: 10
      }
    }
  ],
  severityThresholds: {
    high: 80,
    medium: 50,
    low: 20
  },
  output: {
    type: 'html',
    path: './output',
    includeTimestamp: true
  },
  pythonEngine: {
    path: '../src',
    timeout: 30000
  },
  logLevel: 'info'
};

let currentConfig: Config | null = null;

/**
 * 加载配置文件
 * @param configPath 配置文件路径，若不提供则使用默认配置
 */
export function loadConfig(configPath?: string): Config {
  if (configPath && fs.existsSync(configPath)) {
    try {
      const fileContent = fs.readFileSync(configPath, 'utf-8');
      const userConfig = yaml.load(fileContent) as Partial<Config>;
      // 合并默认配置和用户配置
      currentConfig = mergeConfig(DEFAULT_CONFIG, userConfig);
    } catch (error) {
      console.error(`加载配置文件失败: ${configPath}`, error);
      currentConfig = DEFAULT_CONFIG;
    }
  } else {
    currentConfig = DEFAULT_CONFIG;
  }

  return currentConfig;
}

/**
 * 获取当前配置
 */
export function getConfig(): Config {
  if (!currentConfig) {
    currentConfig = DEFAULT_CONFIG;
  }
  return currentConfig;
}

/**
 * 获取规则配置
 */
export function getRuleConfig(ruleId: string): RuleConfig | undefined {
  const config = getConfig();
  return config.rules.find(r => r.id === ruleId);
}

/**
 * 获取所有启用的规则
 */
export function getEnabledRules(): RuleConfig[] {
  const config = getConfig();
  return config.rules.filter(r => r.enabled);
}

/**
 * 获取严重程度阈值
 */
export function getSeverityThresholds(): SeverityThreshold {
  const config = getConfig();
  return config.severityThresholds;
}

/**
 * 验证配置是否合法
 */
export function validateConfig(config: Config): { valid: boolean; errors: string[] } {
  const errors: string[] = [];

  if (!config.version) {
    errors.push('配置缺少 version 字段');
  }

  if (!config.rules || !Array.isArray(config.rules)) {
    errors.push('rules 必须是数组');
  } else {
    config.rules.forEach((rule, index) => {
      if (!rule.id) {
        errors.push(`规则 ${index} 缺少 id 字段`);
      }
      if (!rule.name) {
        errors.push(`规则 ${index} 缺少 name 字段`);
      }
      if (rule.severity && !['high', 'medium', 'low'].includes(rule.severity)) {
        errors.push(`规则 ${rule.id} 的 severity 必须是 high/medium/low`);
      }
    });
  }

  if (!config.severityThresholds) {
    errors.push('缺少 severityThresholds 配置');
  } else {
    const thresholds = config.severityThresholds;
    if (typeof thresholds.high !== 'number' || typeof thresholds.medium !== 'number' || typeof thresholds.low !== 'number') {
      errors.push('severityThresholds 的值必须是数字');
    }
    if (thresholds.high <= thresholds.medium || thresholds.medium <= thresholds.low) {
      errors.push('严重程度阈值设置不合理：high > medium > low');
    }
  }

  return {
    valid: errors.length === 0,
    errors
  };
}

/**
 * 合并默认配置和用户配置
 */
function mergeConfig(defaultConfig: Config, userConfig: Partial<Config>): Config {
  const merged: Config = JSON.parse(JSON.stringify(defaultConfig));

  if (userConfig.version) merged.version = userConfig.version;
  if (userConfig.output) merged.output = { ...merged.output, ...userConfig.output };
  if (userConfig.pythonEngine) merged.pythonEngine = { ...merged.pythonEngine, ...userConfig.pythonEngine };
  if (userConfig.logLevel) merged.logLevel = userConfig.logLevel;

  if (userConfig.rules && Array.isArray(userConfig.rules)) {
    // 用用户配置覆盖默认规则
    userConfig.rules.forEach(userRule => {
      const index = merged.rules.findIndex(r => r.id === userRule.id);
      if (index >= 0) {
        merged.rules[index] = { ...merged.rules[index], ...userRule };
      } else {
        merged.rules.push(userRule);
      }
    });
  }

  if (userConfig.severityThresholds) {
    merged.severityThresholds = { ...merged.severityThresholds, ...userConfig.severityThresholds };
  }

  return merged;
}

export { DEFAULT_CONFIG };