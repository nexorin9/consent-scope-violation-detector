# 贡献指南

感谢您对 consent-scope-violation-detector 项目的关注！我们欢迎任何形式的贡献。

## 贡献方式

### 报告问题

如果您发现了 bug 或有功能建议，请通过 GitHub Issues 提交。请包含：

- 清晰的标题和描述
- 复现步骤
- 预期行为 vs 实际行为
- 环境信息（Python 版本、Node.js 版本等）

### 提交代码

1. **Fork 仓库**
2. **创建分支**：`git checkout -b feature/your-feature-name`
3. **编写代码**：遵守项目的代码规范
4. **添加测试**：确保新功能有对应的测试覆盖
5. **提交代码**：使用清晰的提交信息
6. **创建 Pull Request**

## 代码规范

### Python 代码

- 遵循 PEP 8 规范
- 使用 type hints
- 添加 docstring
- 单元测试使用 pytest

```python
def detect_violations(consents: List[ConsentRule], orders: List[MedicalOrder]) -> List[Violation]:
    """
    检测违规列表。

    Args:
        consents: 同意书规则列表
        orders: 医嘱列表

    Returns:
        违规列表
    """
    violations = []
    # ... 检测逻辑
    return violations
```

### TypeScript 代码

- 遵循 ESLint 规则
- 使用 strict 模式
- 添加 JSDoc 注释

```typescript
interface Violation {
  id: string;
  type: ViolationType;
  severity: Severity;
  description: string;
}
```

## 目录结构

```
consent-scope-violation-detector/
├── src/                    # Python 源代码
│   ├── data_adapter.py     # 数据适配层
│   ├── consent_parser.py    # 同意书解析引擎
│   ├── rules_engine.py      # 规则引擎
│   └── report_generator.py  # 报告生成器
├── src-ts/                 # TypeScript/Node.js CLI
│   ├── src/
│   │   ├── commands/       # CLI 命令
│   │   ├── types/          # 类型定义
│   │   ├── config/         # 配置管理
│   │   └── validators/     # 数据验证
│   └── dist/               # 编译输出
├── templates/              # HTML 报告模板
├── data/                   # 示例数据
├── config/                 # 配置文件
└── docs/                   # 文档
```

## 测试要求

- 所有新功能必须包含单元测试
- 修复 bug 时必须添加回归测试
- 运行测试：`pytest`（Python）、`npm test`（TypeScript）

## 开发环境设置

```bash
# 克隆仓库
git clone <repository-url>
cd consent-scope-violation-detector

# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Node.js 依赖
cd src-ts
npm install

# 编译 TypeScript
npm run build

# 运行测试
pytest
npm test
```

## 许可证

通过提交代码，您同意将您的贡献以 MIT 许可证发布。