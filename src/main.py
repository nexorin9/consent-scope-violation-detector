"""
知情同意书合规检测系统 - Python CLI 入口
整合数据适配层、解析引擎、规则引擎、报告生成器

用法:
    python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json
    python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --format json --output report.json
    python -m src.main --examples  # 使用内置示例数据
"""

import argparse
import json
import sys
import os
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

# 添加 src 目录到路径以便导入模块
sys.path.insert(0, str(Path(__file__).parent))

from data_adapter import ConsentForm, MedicalOrder, simulate_consent_forms, simulate_orders, load_from_json
from consent_parser import parse_consent_form, parse_multiple_forms, rules_to_dict
from rules_engine import detect_violations, violations_to_dict
from report_generator import (
    generate_violation_report,
    to_json,
    to_csv,
    save_report,
    DetectionResult
)


def parse_arguments() -> argparse.Namespace:
    """
    解析命令行参数

    Returns:
        解析后的参数对象
    """
    parser = argparse.ArgumentParser(
        prog="consent-detect",
        description="知情同意书合规范围实时比对与矛盾检测系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 使用示例数据运行检测
  python -m src.main --examples

  # 指定同意书和医嘱数据文件
  python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json

  # 输出 JSON 格式报告
  python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --format json --output report.json

  # 输出 CSV 格式报告（按科室）
  python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --format csv --output report.csv

  # 详细输出模式
  python -m src.main --consent-file data/sample_consent_forms.json --orders-file data/sample_orders.json --verbose
        """
    )

    parser.add_argument(
        "--consent-file",
        type=str,
        help="同意书 JSON 文件路径"
    )

    parser.add_argument(
        "--orders-file",
        type=str,
        help="医嘱 JSON 文件路径"
    )

    parser.add_argument(
        "--examples",
        action="store_true",
        help="使用内置示例数据运行检测"
    )

    parser.add_argument(
        "--format",
        type=str,
        choices=["json", "csv"],
        default="json",
        help="输出报告格式 (默认: json)"
    )

    parser.add_argument(
        "--output",
        type=str,
        help="输出报告文件路径 (默认: 输出到标准输出)"
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="显示详细输出"
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )

    return parser.parse_args()


def load_data(
    consent_file: Optional[str],
    orders_file: Optional[str],
    use_examples: bool = False,
    verbose: bool = False
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    加载同意书和医嘱数据

    Args:
        consent_file: 同意书文件路径
        orders_file: 医嘱文件路径
        use_examples: 是否使用示例数据
        verbose: 是否显示详细输出

    Returns:
        (同意书列表, 医嘱列表)

    Raises:
        FileNotFoundError: 指定文件不存在
        ValueError: 数据格式错误
    """
    if use_examples:
        if verbose:
            print("正在加载内置示例数据...")
        consent_forms = simulate_consent_forms()
        medical_orders = simulate_orders()
        return consent_forms, medical_orders

    consent_forms = []
    medical_orders = []

    if consent_file:
        if not os.path.exists(consent_file):
            raise FileNotFoundError(f"同意书文件不存在: {consent_file}")
        try:
            consent_forms = load_from_json(consent_file, data_type="consent")
        except ValueError as e:
            raise ValueError(f"同意书数据格式错误: {e}")
        except IOError as e:
            raise IOError(f"读取同意书文件失败: {e}")
        if verbose:
            print(f"已加载 {len(consent_forms)} 份同意书: {consent_file}")

    if orders_file:
        if not os.path.exists(orders_file):
            raise FileNotFoundError(f"医嘱文件不存在: {orders_file}")
        try:
            medical_orders = load_from_json(orders_file, data_type="order")
        except ValueError as e:
            raise ValueError(f"医嘱数据格式错误: {e}")
        except IOError as e:
            raise IOError(f"读取医嘱文件失败: {e}")
        if verbose:
            print(f"已加载 {len(medical_orders)} 条医嘱: {orders_file}")

    return consent_forms, medical_orders


def run_detection(
    consent_forms: List[Dict[str, Any]],
    medical_orders: List[Dict[str, Any]],
    verbose: bool = False
) -> DetectionResult:
    """
    执行完整检测流程

    Args:
        consent_forms: 同意书列表
        medical_orders: 医嘱列表
        verbose: 是否显示详细输出

    Returns:
        检测结果对象
    """
    # 转换 ConsentForm/MedicalOrder dataclass 对象为字典
    consent_forms_dict = []
    for form in consent_forms:
        if hasattr(form, 'to_dict'):
            consent_forms_dict.append(form.to_dict())
        else:
            consent_forms_dict.append(form)

    medical_orders_dict = []
    for order in medical_orders:
        if hasattr(order, 'to_dict'):
            medical_orders_dict.append(order.to_dict())
        else:
            medical_orders_dict.append(order)

    if verbose:
        print("\n" + "=" * 60)
        print("开始知情同意书合规检测")
        print("=" * 60)
        print(f"待检测同意书数量: {len(consent_forms_dict)}")
        print(f"待检测医嘱数量: {len(medical_orders_dict)}")

    # 解析同意书为规则
    if verbose:
        print("\n[1/3] 正在解析同意书...")
    rules_by_form_raw = parse_multiple_forms(consent_forms_dict)
    # convert ConsentRule objects to dicts for detect_violations
    rules_by_form = {form_id: [r.to_dict() for r in rules] for form_id, rules in rules_by_form_raw.items()}
    total_rules = sum(len(rules) for rules in rules_by_form.values())
    if verbose:
        print(f"      解析完成，共提取 {total_rules} 条规则")

    # 执行违规检测
    if verbose:
        print("\n[2/3] 正在执行违规检测...")
    violations = detect_violations(consent_forms_dict, medical_orders_dict, rules_by_form)
    if verbose:
        print(f"      检测完成，发现 {len(violations)} 条违规")

    # 生成报告
    if verbose:
        print("\n[3/3] 正在生成报告...")
    result = generate_violation_report(violations)

    if verbose:
        print("\n" + "=" * 60)
        print("检测摘要")
        print("=" * 60)
        print(f"总违规数: {result.summary.total_violations}")
        print(f"  - 高危: {result.summary.high_severity_count}")
        print(f"  - 中危: {result.summary.medium_severity_count}")
        print(f"  - 低危: {result.summary.low_severity_count}")
        print(f"涉及患者数: {len(result.summary.patients_involved)}")
        print(f"涉及科室数: {len(result.summary.departments_involved)}")
        print("=" * 60)

    return result


def output_report(
    result: DetectionResult,
    output_format: str,
    output_file: Optional[str] = None,
    verbose: bool = False
) -> None:
    """
    输出报告到文件或标准输出

    Args:
        result: 检测结果
        output_format: 输出格式 (json/csv)
        output_file: 输出文件路径
        verbose: 是否显示详细输出
    """
    if output_file:
        if verbose:
            print(f"\n正在保存报告到: {output_file}")
        save_report(result, output_file, output_format)
        if verbose:
            print(f"报告已保存: {output_file}")
    else:
        # 输出到标准输出
        if output_format == "json":
            print(to_json(result))
        else:
            print(to_csv(result.violations))


def print_banner() -> None:
    """打印欢迎横幅"""
    banner = """
╔══════════════════════════════════════════════════════════╗
║       知情同意书合规范围实时比对与矛盾检测系统           ║
║       Consent Scope Violation Detector v1.0              ║
╚══════════════════════════════════════════════════════════╝
    """
    print(banner)


def main() -> int:
    """
    主入口函数

    Returns:
        退出码 (0: 成功, 1: 错误)
    """
    print_banner()

    try:
        args = parse_arguments()

        # 验证参数
        if not args.examples and not (args.consent_file and args.orders_file):
            print("错误: 请指定 --consent-file 和 --orders-file，或使用 --examples", file=sys.stderr)
            print("\n使用 --help 查看更多帮助信息", file=sys.stderr)
            return 1

        # 加载数据
        try:
            consent_forms, medical_orders = load_data(
                args.consent_file,
                args.orders_file,
                args.examples,
                args.verbose
            )
        except (FileNotFoundError, ValueError) as e:
            print(f"错误: {e}", file=sys.stderr)
            return 1

        # 检查是否有数据
        if not consent_forms:
            print("错误: 未找到同意书数据", file=sys.stderr)
            return 1

        if not medical_orders:
            print("警告: 未找到医嘱数据，将跳过违规检测", file=sys.stderr)
            return 0

        # 执行检测
        result = run_detection(
            consent_forms,
            medical_orders,
            verbose=args.verbose
        )

        # 输出报告
        output_report(
            result,
            args.format,
            args.output,
            verbose=args.verbose
        )

        # 如果没有输出到文件，在终端显示摘要
        if not args.output and args.verbose:
            print("\n违规摘要:")
            print(f"  总数: {result.summary.total_violations}")
            for group in result.by_severity:
                if group.count > 0:
                    print(f"  {group.group_name}: {group.count}")

        return 0

    except KeyboardInterrupt:
        print("\n\n操作已取消", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"\n错误: {e}", file=sys.stderr)
        if args.verbose if 'args' in dir() else False:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())