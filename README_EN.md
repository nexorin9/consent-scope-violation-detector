# Consent Scope Violation Real-time Comparison and Conflict Detection System

## Project Overview

**consent-scope-violation-detector** is a tool system for detecting compliance scope violations in hospital informed consent forms. The system parses consent text into structured rules (permitted operations × scope), compares them in real-time with HIS (Hospital Information System) orders, detects operations that exceed authorized scope, and outputs a conflict list for the medical affairs department's reference.

## Core Features

- **Consent Parser Engine**: Parses natural language consent clauses into structured rules
- **Rules Engine**: Detects conflicts such as out-of-scope operations, expired operations, route/dosage violations
- **Conflict Report Generator**: Generates violation summary statistics and remediation suggestions
- **Multi-format Output**: Supports JSON, CSV, and HTML visualization reports

## Tech Stack

- **Core Engine**: Python (data adapter layer + consent parser + rules engine + report generator)
- **CLI/Visualization**: TypeScript/Node.js (CLI wrapper + HTML reports)

## Directory Structure

```
consent-scope-violation-detector/
├── src/                    # Python source code
│   ├── data_adapter.py     # Data adapter layer
│   ├── consent_parser.py    # Consent parser engine
│   ├── rules_engine.py      # Rules engine
│   ├── report_generator.py  # Report generator
│   └── main.py             # CLI entry point
├── src-ts/                 # TypeScript/Node.js CLI
├── templates/              # HTML report templates
├── data/                   # Sample data
├── config/                 # Configuration files
├── docs/                   # Documentation
├── README.md               # Chinese documentation (this file)
├── README_EN.md            # English documentation (generated in Phase 6)
├── requirements.txt        # Python dependencies
└── package.json            # Node.js dependencies
```

## Installation

### Python Dependencies

```bash
pip install -r requirements.txt
```

### Node.js Dependencies

```bash
cd src-ts
npm install
npm run build
```

## Usage

### Basic Usage

```bash
# Using Python CLI
python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --output report.json

# Using Node.js CLI
node dist/index.js detect --consent data/sample_consent_forms.json --orders data/sample_orders.json
```

### Generate HTML Report

```bash
node dist/index.js report --input report.json --output report.html
```

### View Help

```bash
python -m src.main --help
node dist/index.js --help
```

## Output Description

Detection results include:

- **Violation Summary**: Total violations, high-risk count, departments involved
- **Violation List**: Categorized by patient/department/severity
- **Remediation Suggestions**: Rule-based remediation recommendations

## Applicable Scenarios

- Daily compliance checks by medical affairs department
- Self-inspection for hospital grade evaluation preparation
- Continuous improvement of medical quality

## Documentation

Detailed documentation is located in the `docs/` directory:

| Document | Description |
|------|------|
| [User Guide](docs/user-guide.md) | Complete installation, usage, and configuration guide |
| [Data Dictionary](docs/data-dictionary.md) | Detailed data structure definitions |
| [API Reference](docs/api-reference.md) | Python/TypeScript API documentation |
| [Configuration Guide](../config/README.md) | YAML configuration file details |

## License

MIT

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
