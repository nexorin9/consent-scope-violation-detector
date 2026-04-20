"""
矛盾报告生成器
将检测结果生成为结构化报告（JSON/CSV格式）
包含：违规汇总统计、违规清单（按患者/科室/严重程度分类）、整改建议
"""

import json
import csv
import io
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
from dataclasses import asdict

try:
    from rules_engine import Violation, Severity
except ModuleNotFoundError:
    from src.rules_engine import Violation, Severity


class ReportSummary:
    """报告汇总统计"""

    def __init__(self):
        self.total_violations: int = 0
        self.high_severity_count: int = 0
        self.medium_severity_count: int = 0
        self.low_severity_count: int = 0
        self.departments_involved: List[str] = []
        self.patients_involved: List[str] = []
        self.violation_types: Dict[str, int] = {}
        self.detection_time: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_violations": self.total_violations,
            "high_severity_count": self.high_severity_count,
            "medium_severity_count": self.medium_severity_count,
            "low_severity_count": self.low_severity_count,
            "departments_involved": self.departments_involved,
            "patients_involved": self.patients_involved,
            "violation_types": self.violation_types,
            "detection_time": self.detection_time
        }


class ViolationGroup:
    """违规分组结果"""

    def __init__(self, group_name: str, violations: List[Violation]):
        self.group_name = group_name
        self.violations = violations
        self.count: int = len(violations)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "group_name": self.group_name,
            "count": self.count,
            "violations": [v.to_dict() for v in self.violations]
        }


class DetectionResult:
    """完整检测结果"""

    def __init__(
        self,
        violations: List[Violation],
        summary: ReportSummary,
        by_patient: List[ViolationGroup],
        by_dept: List[ViolationGroup],
        by_severity: List[ViolationGroup]
    ):
        self.violations = violations
        self.summary = summary
        self.by_patient = by_patient
        self.by_dept = by_dept
        self.by_severity = by_severity

    def to_dict(self) -> Dict[str, Any]:
        return {
            "summary": self.summary.to_dict(),
            "by_patient": [g.to_dict() for g in self.by_patient],
            "by_department": [g.to_dict() for g in self.by_dept],
            "by_severity": [g.to_dict() for g in self.by_severity],
            "all_violations": [v.to_dict() for v in self.violations]
        }


def get_summary_stats(violations: List[Violation]) -> ReportSummary:
    """
    计算违规汇总统计

    Args:
        violations: 违规列表

    Returns:
        汇总统计对象
    """
    summary = ReportSummary()

    if not violations:
        summary.detection_time = datetime.now().isoformat()
        return summary

    summary.total_violations = len(violations)

    # 按严重程度统计
    severity_counts = defaultdict(int)
    for v in violations:
        severity_counts[v.severity] += 1

    summary.high_severity_count = severity_counts.get(Severity.HIGH.value, 0)
    summary.medium_severity_count = severity_counts.get(Severity.MEDIUM.value, 0)
    summary.low_severity_count = severity_counts.get(Severity.LOW.value, 0)

    # 收集涉及科室和患者
    departments = set()
    patients = set()
    for v in violations:
        if v.order_id:
            # 尝试从 evidence 中提取科室信息
            for evidence in v.evidence:
                if "科室" in evidence:
                    # 格式: "科室: 肝胆外科"
                    parts = evidence.split(":")
                    if len(parts) >= 2:
                        departments.add(parts[1].strip())
        patients.add(v.patient_id)

    summary.departments_involved = sorted(list(departments))
    summary.patients_involved = sorted(list(patients))

    # 统计违规类型
    type_counts = defaultdict(int)
    for v in violations:
        type_counts[v.violation_type] += 1
    summary.violation_types = dict(type_counts)

    summary.detection_time = datetime.now().isoformat()

    return summary


def group_by_patient(violations: List[Violation]) -> List[ViolationGroup]:
    """
    按患者分组违规记录

    Args:
        violations: 违规列表

    Returns:
        按患者分组的违规组列表
    """
    groups: Dict[str, List[Violation]] = defaultdict(list)

    for v in violations:
        patient_key = f"{v.patient_id}_{v.patient_name}"
        groups[patient_key].append(v)

    result = []
    for patient_key, patient_violations in sorted(groups.items()):
        result.append(ViolationGroup(patient_key, patient_violations))

    return result


def group_by_dept(violations: List[Violation]) -> List[ViolationGroup]:
    """
    按科室分组违规记录

    Args:
        violations: 违规列表

    Returns:
        按科室分组的违规组列表
    """
    groups: Dict[str, List[Violation]] = defaultdict(list)

    for v in violations:
        # 从 evidence 中提取科室信息
        dept = "未知科室"
        for evidence in v.evidence:
            if "科室" in evidence:
                parts = evidence.split(":")
                if len(parts) >= 2:
                    dept = parts[1].strip()
                    break
        groups[dept].append(v)

    result = []
    for dept, dept_violations in sorted(groups.items(), key=lambda x: -len(x[1])):
        result.append(ViolationGroup(dept, dept_violations))

    return result


def group_by_severity(violations: List[Violation]) -> List[ViolationGroup]:
    """
    按严重程度分组

    Args:
        violations: 违规列表

    Returns:
        按严重程度分组的违规组列表
    """
    groups: Dict[str, List[Violation]] = defaultdict(list)

    for v in violations:
        severity_label = {
            Severity.HIGH.value: "高危（高风险）",
            Severity.MEDIUM.value: "中危（需关注）",
            Severity.LOW.value: "低危（轻微偏离）"
        }.get(v.severity, v.severity)
        groups[severity_label].append(v)

    # 按高/中/低顺序排列
    order = ["高危（高风险）", "中危（需关注）", "低危（轻微偏离）"]
    result = []
    for label in order:
        if label in groups:
            result.append(ViolationGroup(label, groups[label]))

    return result


def generate_remediation_suggestions(violation: Violation) -> str:
    """
    为单条违规生成规则化整改建议

    Args:
        violation: 违规记录

    Returns:
        整改建议文本
    """
    if violation.suggested_action:
        return violation.suggested_action

    # 根据违规类型生成建议
    suggestions = {
        "scope": "核实操作必要性，如确属必要需补充签署同意书",
        "forbidden": "立即停止该操作，通知主诊医师和医务科",
        "time_window": "该同意书已过期，需重新签署或补充签署",
        "route": "确认给药途径是否正确，如需变更需患者知情同意",
        "dosage": "核对剂量是否正确，如超出常规剂量需重新评估用药方案",
        "body_part": "核查手术/操作部位，如部位错误需重新签署同意书"
    }

    base_suggestion = suggestions.get(
        violation.violation_type,
        "核实操作是否符合患者知情同意范围，如有问题及时整改"
    )

    return base_suggestion


def generate_remediation_report(violations: List[Violation]) -> List[Dict[str, Any]]:
    """
    生成整改建议报告

    Args:
        violations: 违规列表

    Returns:
        包含整改建议的违规列表
    """
    result = []

    for v in violations:
        suggestion = generate_remediation_suggestions(v)
        item = v.to_dict()
        item["remediation_suggestion"] = suggestion
        result.append(item)

    return result


def generate_violation_report(violations: List[Violation]) -> DetectionResult:
    """
    生成完整违规检测报告

    Args:
        violations: 违规列表

    Returns:
        完整检测结果对象
    """
    # 计算汇总统计
    summary = get_summary_stats(violations)

    # 按患者分组
    by_patient = group_by_patient(violations)

    # 按科室分组
    by_dept = group_by_dept(violations)

    # 按严重程度分组
    by_severity = group_by_severity(violations)

    return DetectionResult(
        violations=violations,
        summary=summary,
        by_patient=by_patient,
        by_dept=by_dept,
        by_severity=by_severity
    )


def to_json(result: DetectionResult, pretty: bool = True) -> str:
    """
    将检测结果导出为 JSON 格式

    Args:
        result: 检测结果
        pretty: 是否格式化输出

    Returns:
        JSON 字符串
    """
    if pretty:
        return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)
    return json.dumps(result.to_dict(), ensure_ascii=False)


def to_csv(violations: List[Violation]) -> str:
    """
    将违规列表导出为 CSV 格式

    Args:
        violations: 违规列表

    Returns:
        CSV 字符串
    """
    if not violations:
        return ""

    output = io.StringIO()
    fieldnames = [
        "violation_id",
        "patient_id",
        "patient_name",
        "form_id",
        "order_id",
        "violation_type",
        "severity",
        "description",
        "suggested_action",
        "detected_at"
    ]

    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
    writer.writeheader()

    for v in violations:
        row = {
            "violation_id": v.violation_id,
            "patient_id": v.patient_id,
            "patient_name": v.patient_name,
            "form_id": v.form_id,
            "order_id": v.order_id,
            "violation_type": v.violation_type,
            "severity": v.severity,
            "description": v.description,
            "suggested_action": generate_remediation_suggestions(v),
            "detected_at": v.detected_at
        }
        writer.writerow(row)

    return output.getvalue()


def to_csv_by_group(result: DetectionResult) -> Dict[str, str]:
    """
    按分组导出 CSV（返回多个 CSV 字符串的字典）

    Args:
        result: 检测结果

    Returns:
        包含不同分组的 CSV 字符串的字典
    """
    return {
        "by_patient": to_csv_by_patient(result.by_patient),
        "by_department": to_csv_by_department(result.by_dept),
        "by_severity": to_csv_by_severity(result.by_severity)
    }


def to_csv_by_patient(patient_groups: List[ViolationGroup]) -> str:
    """按患者分组导出 CSV"""
    if not patient_groups:
        return ""

    output = io.StringIO()
    fieldnames = [
        "patient_id",
        "patient_name",
        "violation_count",
        "violation_details",
        "suggested_actions"
    ]

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for group in patient_groups:
        # 安全处理 group_name，兼容无下划线的情况
        parts = group.group_name.split("_", 1)
        patient_id = parts[0] if parts else "未知"
        patient_name = parts[1] if len(parts) > 1 else patient_id
        details = "; ".join([
            f"{v.violation_type}({v.severity}): {v.description}"
            for v in group.violations
        ])
        actions = "; ".join([
            generate_remediation_suggestions(v)
            for v in group.violations
        ])

        writer.writerow({
            "patient_id": patient_id,
            "patient_name": patient_name,
            "violation_count": group.count,
            "violation_details": details,
            "suggested_actions": actions
        })

    return output.getvalue()


def to_csv_by_department(dept_groups: List[ViolationGroup]) -> str:
    """按科室分组导出 CSV"""
    if not dept_groups:
        return ""

    output = io.StringIO()
    fieldnames = [
        "department",
        "violation_count",
        "high_risk_count",
        "medium_risk_count",
        "low_risk_count",
        "violation_types"
    ]

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for group in dept_groups:
        type_counts = defaultdict(int)
        severity_counts = defaultdict(int)
        for v in group.violations:
            type_counts[v.violation_type] += 1
            severity_counts[v.severity] += 1

        writer.writerow({
            "department": group.group_name,
            "violation_count": group.count,
            "high_risk_count": severity_counts.get(Severity.HIGH.value, 0),
            "medium_risk_count": severity_counts.get(Severity.MEDIUM.value, 0),
            "low_risk_count": severity_counts.get(Severity.LOW.value, 0),
            "violation_types": "; ".join([f"{k}: {v}" for k, v in type_counts.items()])
        })

    return output.getvalue()


def to_csv_by_severity(severity_groups: List[ViolationGroup]) -> str:
    """按严重程度分组导出 CSV"""
    if not severity_groups:
        return ""

    output = io.StringIO()
    fieldnames = [
        "severity_level",
        "violation_count",
        "patient_count",
        "department_count",
        "description"
    ]

    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()

    for group in severity_groups:
        patients = set(v.patient_id for v in group.violations)
        departments = set()
        for v in group.violations:
            for evidence in v.evidence:
                if "科室" in evidence:
                    parts = evidence.split(":")
                    if len(parts) >= 2:
                        departments.add(parts[1].strip())
                    break

        descriptions = "; ".join(set(v.description for v in group.violations))

        writer.writerow({
            "severity_level": group.group_name,
            "violation_count": group.count,
            "patient_count": len(patients),
            "department_count": len(departments),
            "description": descriptions[:200]  # 限制描述长度
        })

    return output.getvalue()


def save_report(result: DetectionResult, file_path: str, format: str = "json") -> None:
    """
    保存报告到文件

    Args:
        result: 检测结果
        file_path: 输出文件路径
        format: 输出格式（json 或 csv）
    """
    if format == "json":
        content = to_json(result)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
    elif format == "csv":
        # 保存主 CSV
        csv_content = to_csv(result.violations)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(csv_content)
    else:
        raise ValueError(f"Unsupported format: {format}")


# ============ pytest 单元测试 ============

def test_get_summary_stats():
    """测试汇总统计生成"""
    from rules_engine import Violation, ViolationType

    violations = [
        Violation(
            violation_id="vio_001",
            form_id="CF-001",
            order_id="ORD-001",
            patient_id="P001",
            patient_name="张三",
            violation_type=ViolationType.SCOPE.value,
            severity=Severity.HIGH.value,
            description="超范围操作",
            evidence=["科室: 肝胆外科", "授权操作: 胆囊切除术", "医嘱操作: 胃癌根治术"],
            suggested_action="立即停止操作",
            detected_at="2024-01-15T10:00:00"
        ),
        Violation(
            violation_id="vio_002",
            form_id="CF-002",
            order_id="ORD-002",
            patient_id="P001",
            patient_name="张三",
            violation_type=ViolationType.TIME_WINDOW.value,
            severity=Severity.MEDIUM.value,
            description="超出有效期",
            evidence=["过期时间: 2024-01-08"],
            suggested_action="重新签署",
            detected_at="2024-01-15T11:00:00"
        )
    ]

    summary = get_summary_stats(violations)

    assert summary.total_violations == 2
    assert summary.high_severity_count == 1
    assert summary.medium_severity_count == 1
    assert len(summary.patients_involved) == 1
    print("test_get_summary_stats PASSED")


def test_group_by_patient():
    """测试按患者分组"""
    from rules_engine import Violation, ViolationType

    violations = [
        Violation(
            violation_id="vio_001",
            form_id="CF-001",
            order_id="ORD-001",
            patient_id="P001",
            patient_name="张三",
            violation_type=ViolationType.SCOPE.value,
            severity=Severity.HIGH.value,
            description="测试1",
            evidence=[],
            suggested_action="",
            detected_at="2024-01-15T10:00:00"
        ),
        Violation(
            violation_id="vio_002",
            form_id="CF-002",
            order_id="ORD-002",
            patient_id="P002",
            patient_name="李四",
            violation_type=ViolationType.TIME_WINDOW.value,
            severity=Severity.MEDIUM.value,
            description="测试2",
            evidence=[],
            suggested_action="",
            detected_at="2024-01-15T11:00:00"
        )
    ]

    groups = group_by_patient(violations)

    assert len(groups) == 2
    assert any(g.group_name == "P001_张三" for g in groups)
    assert any(g.group_name == "P002_李四" for g in groups)
    print("test_group_by_patient PASSED")


def test_group_by_severity():
    """测试按严重程度分组"""
    from rules_engine import Violation, ViolationType

    violations = [
        Violation(
            violation_id="vio_001",
            form_id="CF-001",
            order_id="ORD-001",
            patient_id="P001",
            patient_name="张三",
            violation_type=ViolationType.SCOPE.value,
            severity=Severity.HIGH.value,
            description="高危测试",
            evidence=[],
            suggested_action="",
            detected_at="2024-01-15T10:00:00"
        ),
        Violation(
            violation_id="vio_002",
            form_id="CF-002",
            order_id="ORD-002",
            patient_id="P002",
            patient_name="李四",
            violation_type=ViolationType.TIME_WINDOW.value,
            severity=Severity.LOW.value,
            description="低危测试",
            evidence=[],
            suggested_action="",
            detected_at="2024-01-15T11:00:00"
        )
    ]

    groups = group_by_severity(violations)

    assert len(groups) == 2
    high_group = next((g for g in groups if "高危" in g.group_name), None)
    assert high_group is not None
    assert high_group.count == 1
    print("test_group_by_severity PASSED")


def test_generate_violation_report():
    """测试完整报告生成"""
    from rules_engine import Violation, ViolationType

    violations = [
        Violation(
            violation_id="vio_001",
            form_id="CF-001",
            order_id="ORD-001",
            patient_id="P001",
            patient_name="张三",
            violation_type=ViolationType.SCOPE.value,
            severity=Severity.HIGH.value,
            description="超范围操作",
            evidence=["科室: 肝胆外科"],
            suggested_action="停止操作",
            detected_at="2024-01-15T10:00:00"
        )
    ]

    result = generate_violation_report(violations)

    assert result.summary.total_violations == 1
    assert len(result.by_patient) == 1
    assert len(result.by_severity) >= 1
    print("test_generate_violation_report PASSED")


def test_to_csv():
    """测试 CSV 导出"""
    from rules_engine import Violation, ViolationType

    violations = [
        Violation(
            violation_id="vio_001",
            form_id="CF-001",
            order_id="ORD-001",
            patient_id="P001",
            patient_name="张三",
            violation_type=ViolationType.SCOPE.value,
            severity=Severity.HIGH.value,
            description="超范围操作",
            evidence=[],
            suggested_action="停止操作",
            detected_at="2024-01-15T10:00:00"
        )
    ]

    csv_content = to_csv(violations)

    assert "violation_id" in csv_content
    assert "P001" in csv_content
    assert "张三" in csv_content
    assert "超范围操作" in csv_content
    print("test_to_csv PASSED")


def test_generate_remediation_suggestions():
    """测试整改建议生成"""
    from rules_engine import Violation, ViolationType

    # 测试有建议的违规
    v_with_suggestion = Violation(
        violation_id="vio_001",
        form_id="CF-001",
        order_id="ORD-001",
        patient_id="P001",
        patient_name="张三",
        violation_type=ViolationType.SCOPE.value,
        severity=Severity.HIGH.value,
        description="测试",
        evidence=[],
        suggested_action="已有建议",
        detected_at="2024-01-15T10:00:00"
    )
    assert generate_remediation_suggestions(v_with_suggestion) == "已有建议"

    # 测试无建议的违规
    v_without_suggestion = Violation(
        violation_id="vio_002",
        form_id="CF-002",
        order_id="ORD-002",
        patient_id="P002",
        patient_name="李四",
        violation_type=ViolationType.TIME_WINDOW.value,
        severity=Severity.MEDIUM.value,
        description="测试",
        evidence=[],
        suggested_action="",
        detected_at="2024-01-15T11:00:00"
    )
    suggestion = generate_remediation_suggestions(v_without_suggestion)
    assert "重新签署" in suggestion

    print("test_generate_remediation_suggestions PASSED")


if __name__ == "__main__":
    print("Running report generator unit tests...")
    test_get_summary_stats()
    test_group_by_patient()
    test_group_by_severity()
    test_generate_violation_report()
    test_to_csv()
    test_generate_remediation_suggestions()
    print("\nAll tests passed!")