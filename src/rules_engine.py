"""
规则引擎 - 合规检测核心
输入解析后的同意书规则和医嘱数据，检测超范围操作、过期操作、途径/剂量违规等矛盾
"""

import json
import re
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict, field
from enum import Enum

try:
    from consent_parser import ConsentRule, ViolationType
except ModuleNotFoundError:
    from src.consent_parser import ConsentRule, ViolationType


class Severity(Enum):
    """违规严重程度"""
    HIGH = "high"    # 高危：直接违规，需立即处理
    MEDIUM = "medium"  # 中危：疑似违规，需人工核实
    LOW = "low"      # 低危：轻微偏离，建议关注


@dataclass
class Violation:
    """违规记录结构"""
    violation_id: str
    form_id: str
    order_id: str
    patient_id: str
    patient_name: str
    violation_type: str  # ViolationType.value
    severity: str  # Severity.value
    description: str  # 违规描述
    evidence: List[str] = field(default_factory=list)  # 证据列表
    suggested_action: str = ""  # 建议处理措施
    detected_at: str = ""  # 检测时间

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def parse_dosage(dosage_str: str) -> Optional[float]:
    """
    解析剂量字符串为数值

    Args:
        dosage_str: 剂量字符串，如 "6g", "2单位", "100ml"

    Returns:
        数值剂量，如果无法解析则返回 None
    """
    if not dosage_str or not isinstance(dosage_str, str):
        return None

    dosage_str = dosage_str.strip()
    if not dosage_str:
        return None

    # 匹配数字+单位模式
    match = re.match(r'^([\d.]+)\s*([a-zA-Z\u4e00-\u9fa5%]+)?$', dosage_str)
    if match:
        try:
            value = float(match.group(1))
            # 排除负数剂量
            if value < 0:
                return None
            unit = match.group(2) if match.group(2) else ""

            # 统一单位转换（简化为克为单位）
            unit_lower = unit.lower()
            if unit_lower in ['mg', '毫克']:
                return value / 1000  # 转为克
            elif unit_lower in ['ml', '毫升']:
                return value  # 假设ml与g近似
            elif unit_lower in ['g', '克']:
                return value
            elif unit_lower in ['单位', 'iu']:
                return value  # 单位保持原样
            else:
                return value
        except (ValueError, TypeError):
            return None
    return None


def normalize_action_text(action: str) -> str:
    """
    标准化操作文本，便于匹配比较

    Args:
        action: 操作文本

    Returns:
        标准化后的文本
    """
    # 去除多余空格，统一大小写
    return re.sub(r'\s+', '', action.lower())


def is_action_matched(order_action: str, allowed_actions: List[str]) -> bool:
    """
    检查医嘱操作是否在允许列表中

    Args:
        order_action: 医嘱操作
        allowed_actions: 允许的操作列表

    Returns:
        是否匹配
    """
    if not allowed_actions:
        return False

    norm_order = normalize_action_text(order_action)

    for allowed in allowed_actions:
        norm_allowed = normalize_action_text(allowed)
        # 完全包含匹配
        if norm_order in norm_allowed or norm_allowed in norm_order:
            return True
        # 关键词匹配
        order_keywords = set(norm_order)
        allowed_keywords = set(norm_allowed)
        if len(order_keywords & allowed_keywords) >= min(2, len(allowed_keywords)):
            return True

    return False


def is_body_part_matched(order_dept: str, scope_body_part: str) -> bool:
    """
    检查手术部位是否匹配

    Args:
        order_dept: 医嘱科室/部位
        scope_body_part: 同意书授权部位

    Returns:
        是否匹配
    """
    if not scope_body_part:
        return True  # 无明确部位限制则默认匹配

    norm_dept = normalize_action_text(order_dept)
    norm_scope = normalize_action_text(scope_body_part)

    return norm_scope in norm_dept or norm_dept in norm_scope


def check_scope_violation(
    rule: ConsentRule,
    order: Dict[str, Any],
    patient_consent_forms: List[Dict[str, Any]]
) -> Optional[Violation]:
    """
    检测医嘱操作是否在同意书授权范围内

    Args:
        rule: 同意书规则
        order: 医嘱数据
        patient_consent_forms: 该患者的所有同意书

    Returns:
        Violation 或 None（无违规）
    """
    # 空数据处理
    if not rule or not order:
        return None

    order_action = order.get("action", "") if isinstance(order, dict) else ""
    order_type = order.get("order_type", "") if isinstance(order, dict) else ""

    # 检查操作类型是否匹配
    item_type_map = {
        "手术": ["手术", "外科"],
        "麻醉": ["麻醉", "镇痛"],
        "有创操作": ["有创操作", "穿刺", "引流"],
        "输血": ["输血", "备血"],
        "特殊检查": ["检查", "检验"],
        "用药": ["用药", "药物治疗"]
    }

    expected_types = item_type_map.get(rule.item_type, [rule.item_type])

    # 如果医嘱类型与规则类型不匹配，可能需要检查
    # 但这里我们主要检查 action 是否在允许范围内

    # 检查是否在禁止操作列表中
    if rule.forbidden_actions:
        for forbidden in rule.forbidden_actions:
            if normalize_action_text(forbidden) in normalize_action_text(order_action):
                return Violation(
                    violation_id=f"vio_{rule.form_id}_{order.get('order_id', 'unknown')}_scope_001",
                    form_id=rule.form_id,
                    order_id=order.get("order_id", ""),
                    patient_id=order.get("patient_id", ""),
                    patient_name=order.get("patient_name", ""),
                    violation_type=ViolationType.FORBIDDEN.value,
                    severity=Severity.HIGH.value,
                    description=f"医嘱操作「{order_action}」属于同意书中禁止的项目「{forbidden}」",
                    evidence=[
                        f"同意书ID: {rule.form_id}",
                        f"禁止操作: {forbidden}",
                        f"医嘱操作: {order_action}"
                    ],
                    suggested_action="立即停止该操作，通知主诊医师和医务科",
                    detected_at=datetime.now().isoformat()
                )

    # 检查是否在允许操作列表中
    if rule.allowed_actions:
        if not is_action_matched(order_action, rule.allowed_actions):
            # 不在允许列表中，可能是超范围
            # 检查是否完全无关的操作
            severity = Severity.MEDIUM.value
            description = f"医嘱操作「{order_action}」未在同意书授权范围内"

            # 如果是同类操作但具体不同，标记为中等风险
            evidence = [
                f"同意书ID: {rule.form_id}",
                f"授权操作: {', '.join(rule.allowed_actions)}",
                f"医嘱操作: {order_action}"
            ]

            return Violation(
                violation_id=f"vio_{rule.form_id}_{order.get('order_id', 'unknown')}_scope_002",
                form_id=rule.form_id,
                order_id=order.get("order_id", ""),
                patient_id=order.get("patient_id", ""),
                patient_name=order.get("patient_name", ""),
                violation_type=ViolationType.SCOPE.value,
                severity=severity,
                description=description,
                evidence=evidence,
                suggested_action="核实操作必要性，如确属必要需补充签署同意书",
                detected_at=datetime.now().isoformat()
            )

    # 检查部位限制
    scope_conditions = rule.scope_conditions
    if "body_part" in scope_conditions and scope_conditions["body_part"]:
        order_dept = order.get("department", "")
        if not is_body_part_matched(order_dept, scope_conditions["body_part"]):
            return Violation(
                violation_id=f"vio_{rule.form_id}_{order.get('order_id', 'unknown')}_body_001",
                form_id=rule.form_id,
                order_id=order.get("order_id", ""),
                patient_id=order.get("patient_id", ""),
                patient_name=order.get("patient_name", ""),
                violation_type=ViolationType.BODY_PART.value,
                severity=Severity.HIGH.value,
                description=f"医嘱科室「{order_dept}」与同意书授权部位「{scope_conditions['body_part']}」不匹配",
                evidence=[
                    f"同意书ID: {rule.form_id}",
                    f"授权部位: {scope_conditions['body_part']}",
                    f"医嘱科室: {order_dept}"
                ],
                suggested_action="核查手术/操作部位，如部位错误需重新签署同意书",
                detected_at=datetime.now().isoformat()
            )

    return None


def check_time_window_violation(
    rule: ConsentRule,
    order: Dict[str, Any]
) -> Optional[Violation]:
    """
    检测医嘱时间是否在同意书有效期内

    Args:
        rule: 同意书规则
        order: 医嘱数据

    Returns:
        Violation 或 None（无违规）
    """
    # 空数据处理
    if not rule or not order:
        return None

    time_window = rule.time_window or {}
    order_time_str = order.get("start_time", "") if isinstance(order, dict) else ""

    if not order_time_str:
        return None

    # 日期格式解析尝试列表
    date_formats = [
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ]

    order_time = None
    for fmt in date_formats:
        try:
            order_time_str_normalized = order_time_str.replace('Z', '+00:00')
            if '%z' in fmt:
                order_time = datetime.strptime(order_time_str_normalized, fmt)
            else:
                order_time = datetime.strptime(order_time_str_normalized.split('.')[0], fmt)
            break
        except (ValueError, AttributeError):
            continue

    if order_time is None:
        return None

    # 检查有效时间
    effective_str = time_window.get("effective", "") if isinstance(time_window, dict) else ""
    if effective_str:
        effective_time = None
        for fmt in date_formats:
            try:
                effective_str_normalized = effective_str.replace('Z', '+00:00')
                if '%z' in fmt:
                    effective_time = datetime.strptime(effective_str_normalized, fmt)
                else:
                    effective_time = datetime.strptime(effective_str_normalized.split('.')[0], fmt)
                break
            except (ValueError, AttributeError):
                continue

        if effective_time and order_time < effective_time:
            return Violation(
                violation_id=f"vio_{rule.form_id}_{order.get('order_id', 'unknown')}_time_001",
                form_id=rule.form_id,
                order_id=order.get("order_id", "") if isinstance(order, dict) else "",
                patient_id=order.get("patient_id", "") if isinstance(order, dict) else "",
                patient_name=order.get("patient_name", "") if isinstance(order, dict) else "",
                violation_type=ViolationType.TIME_WINDOW.value,
                severity=Severity.HIGH.value,
                description=f"医嘱时间 {order_time_str} 早于同意书生效时间 {effective_str}",
                evidence=[
                    f"同意书ID: {rule.form_id}",
                    f"生效时间: {effective_str}",
                    f"医嘱时间: {order_time_str}"
                ],
                suggested_action="确认同意书签署时间，必要时重新签署",
                detected_at=datetime.now().isoformat()
            )

    # 检查过期时间
    expiry_str = time_window.get("expiry", "") if isinstance(time_window, dict) else ""
    if expiry_str:
        expiry_time = None
        for fmt in date_formats:
            try:
                expiry_str_normalized = expiry_str.replace('Z', '+00:00')
                if '%z' in fmt:
                    expiry_time = datetime.strptime(expiry_str_normalized, fmt)
                else:
                    expiry_time = datetime.strptime(expiry_str_normalized.split('.')[0], fmt)
                break
            except (ValueError, AttributeError):
                continue

        if expiry_time and order_time > expiry_time:
            # 计算超出天数
            delta = order_time - expiry_time
            severity = Severity.HIGH if delta.days > 1 else Severity.MEDIUM

            return Violation(
                violation_id=f"vio_{rule.form_id}_{order.get('order_id', 'unknown')}_time_002",
                form_id=rule.form_id,
                order_id=order.get("order_id", "") if isinstance(order, dict) else "",
                patient_id=order.get("patient_id", "") if isinstance(order, dict) else "",
                patient_name=order.get("patient_name", "") if isinstance(order, dict) else "",
                violation_type=ViolationType.TIME_WINDOW.value,
                severity=severity.value,
                description=f"医嘱时间 {order_time_str} 超出同意书有效期 {expiry_str}（超出{delta.days}天）",
                evidence=[
                    f"同意书ID: {rule.form_id}",
                    f"过期时间: {expiry_str}",
                    f"医嘱时间: {order_time_str}",
                    f"超出天数: {delta.days}"
                ],
                suggested_action="该同意书已过期，需重新签署或补充签署",
                detected_at=datetime.now().isoformat()
            )

    return None


def check_route_violation(
    rule: ConsentRule,
    order: Dict[str, Any]
) -> Optional[Violation]:
    """
    检测给药途径是否匹配

    Args:
        rule: 同意书规则
        order: 医嘱数据

    Returns:
        Violation 或 None（无违规）
    """
    # 空数据处理
    if not rule or not order:
        return None

    order_route = order.get("route", "") if isinstance(order, dict) else ""
    if not order_route:
        return None

    scope_conditions = rule.scope_conditions or {}
    authorized_route = scope_conditions.get("route", "") if isinstance(scope_conditions, dict) else ""

    if not authorized_route:
        return None

    # 标准化途径文本
    norm_order_route = normalize_action_text(order_route)
    norm_auth_route = normalize_action_text(authorized_route)

    # 检查途径是否匹配
    route_aliases = {
        "静脉": ["静脉", "iv", "点滴"],
        "静脉滴注": ["静脉滴注", "ivgtt", "点滴"],
        "肌肉": ["肌肉", "im", "肌注"],
        "口服": ["口服", "po", "顿服"],
        "皮下": ["皮下", "ih"],
        "皮内": ["皮内", "id"],
        "吸入": ["吸入", "吸入麻醉"],
        "局部": ["局部", "局麻"]
    }

    # 检查是否在别名列表中
    order_route_matched = False
    auth_route_matched = False

    for canonical, aliases in route_aliases.items():
        if any(alias in norm_order_route for alias in aliases):
            order_route_matched = True
        if any(alias in norm_auth_route for alias in aliases):
            auth_route_matched = True

    # 如果途径不匹配
    if order_route_matched and auth_route_matched:
        # 检查是否相同类别
        order_category = None
        auth_category = None
        for category, aliases in route_aliases.items():
            if any(alias in norm_order_route for alias in aliases):
                order_category = category
            if any(alias in norm_auth_route for alias in aliases):
                auth_category = category

        if order_category != auth_category:
            return Violation(
                violation_id=f"vio_{rule.form_id}_{order.get('order_id', 'unknown')}_route_001",
                form_id=rule.form_id,
                order_id=order.get("order_id", ""),
                patient_id=order.get("patient_id", ""),
                patient_name=order.get("patient_name", ""),
                violation_type=ViolationType.ROUTE.value,
                severity=Severity.MEDIUM.value,
                description=f"给药途径「{order_route}」与同意书授权途径「{authorized_route}」不匹配",
                evidence=[
                    f"同意书ID: {rule.form_id}",
                    f"授权途径: {authorized_route}",
                    f"医嘱途径: {order_route}"
                ],
                suggested_action="确认给药途径是否正确，如需变更需患者知情同意",
                detected_at=datetime.now().isoformat()
            )

    return None


def check_dosage_violation(
    rule: ConsentRule,
    order: Dict[str, Any]
) -> Optional[Violation]:
    """
    检测剂量是否超出同意范围

    Args:
        rule: 同意书规则
        order: 医嘱数据

    Returns:
        Violation 或 None（无违规）
    """
    # 空数据处理
    if not rule or not order:
        return None

    order_dosage = order.get("dosage", "") if isinstance(order, dict) else ""
    if not order_dosage:
        return None

    scope_conditions = rule.scope_conditions or {}
    max_dosage = scope_conditions.get("max_dosage") if isinstance(scope_conditions, dict) else None

    if max_dosage is None:
        # 检查 constraints 中是否有 max_limit
        max_dosage = scope_conditions.get("max_limit")

    if max_dosage is None:
        # 从 constraints 中查找
        constraints = scope_conditions.get("constraints", {})
        if isinstance(constraints, dict):
            max_dosage = constraints.get("max_dosage") or constraints.get("max_limit")

    if max_dosage is None:
        return None

    # 解析剂量
    order_dosage_value = parse_dosage(order_dosage)
    max_dosage_value = parse_dosage(str(max_dosage))

    if order_dosage_value is None or max_dosage_value is None:
        return None

    if order_dosage_value > max_dosage_value:
        ratio = order_dosage_value / max_dosage_value
        severity = Severity.HIGH if ratio > 2 else Severity.MEDIUM

        return Violation(
            violation_id=f"vio_{rule.form_id}_{order.get('order_id', 'unknown')}_dosage_001",
            form_id=rule.form_id,
            order_id=order.get("order_id", ""),
            patient_id=order.get("patient_id", ""),
            patient_name=order.get("patient_name", ""),
            violation_type=ViolationType.DOSAGE.value,
            severity=severity.value,
            description=f"医嘱剂量「{order_dosage}」超出同意书授权最大剂量「{max_dosage}」（超出{ratio:.1f}倍）",
            evidence=[
                f"同意书ID: {rule.form_id}",
                f"授权最大剂量: {max_dosage}",
                f"医嘱剂量: {order_dosage}",
                f"超出比例: {ratio:.1f}倍"
            ],
            suggested_action="核对剂量是否正确，如超出常规剂量需重新评估用药方案",
            detected_at=datetime.now().isoformat()
        )

    return None


def check_multi_consent_conflict(
    patient_id: str,
    forms_by_patient: Dict[str, List[Dict[str, Any]]],
    rules_by_form: Dict[str, List[ConsentRule]]
) -> List[Violation]:
    """
    检测同一患者多份同意书之间的矛盾

    Args:
        patient_id: 患者ID
        forms_by_patient: 按患者分组的同意书
        rules_by_form: 按同意书ID分组的规则

    Returns:
        矛盾列表
    """
    violations = []

    if patient_id not in forms_by_patient:
        return violations

    patient_forms = forms_by_patient[patient_id]

    if len(patient_forms) < 2:
        return violations

    # 收集同一患者的各项授权
    auth_by_type: Dict[str, Dict[str, Any]] = {}

    for form in patient_forms:
        form_id = form.get("form_id", "")
        if form_id not in rules_by_form:
            continue

        form_rules = rules_by_form[form_id]

        for rule in form_rules:
            item_type = rule.item_type

            # 记录已有的授权
            if item_type in auth_by_type:
                existing = auth_by_type[item_type]
                new_actions = set(rule.allowed_actions)

                # 检查是否与已有授权冲突
                existing_actions = set(existing.get("allowed_actions", []))

                # 如果新旧授权完全不同，可能存在矛盾
                if new_actions and existing_actions:
                    # 检查是否有重叠
                    overlap = new_actions & existing_actions
                    if not overlap:
                        # 无重叠，检查是否是同一类型的操作
                        existing_form_type = existing.get("form_type", "")
                        new_form_type = form.get("form_type", "")

                        violations.append(Violation(
                            violation_id=f"vio_multi_{patient_id}_{item_type}_{len(violations)+1}",
                            form_id=form_id,
                            order_id="",
                            patient_id=patient_id,
                            patient_name=form.get("patient_name", ""),
                            violation_type=ViolationType.SCOPE.value,
                            severity=Severity.MEDIUM.value,
                            description=f"患者存在多个同类型「{item_type}」同意书，但授权操作无重叠",
                            evidence=[
                                f"已有授权（来自 {existing_form_type}）: {', '.join(existing_actions)}",
                                f"新授权（来自 {new_form_type}）: {', '.join(new_actions)}"
                            ],
                            suggested_action="核实患者同意书签署情况，确保操作在有效授权范围内",
                            detected_at=datetime.now().isoformat()
                        ))

            # 更新授权记录
            auth_by_type[item_type] = {
                "form_id": form_id,
                "form_type": form.get("form_type", ""),
                "allowed_actions": rule.allowed_actions,
                "effective_time": rule.time_window.get("effective", ""),
                "expiry_time": rule.time_window.get("expiry", "")
            }

    return violations


def get_violation_severity(
    violation_type: str,
    evidence_count: int,
    is_time_violation: bool = False,
    time_exceeded_days: int = 0
) -> str:
    """
    评估违规严重程度

    Args:
        violation_type: 违规类型
        evidence_count: 证据数量
        is_time_violation: 是否为时间相关违规
        time_exceeded_days: 时间超出天数

    Returns:
        严重程度（高/中/低）
    """
    # 禁止操作直接判定为高危
    if violation_type == ViolationType.FORBIDDEN.value:
        return Severity.HIGH.value

    # 部位违规直接判定为高危
    if violation_type == ViolationType.BODY_PART.value:
        return Severity.HIGH.value

    # 时间违规根据超出天数判断
    if is_time_violation:
        if time_exceeded_days > 7:
            return Severity.HIGH.value
        elif time_exceeded_days > 1:
            return Severity.MEDIUM.value
        else:
            return Severity.LOW.value

    # 剂量违规根据超出倍数判断
    if violation_type == ViolationType.DOSAGE.value:
        # 这里简化处理，实际应解析具体数值
        return Severity.MEDIUM.value

    # 根据证据数量和类型综合判断
    if evidence_count >= 3:
        return Severity.MEDIUM.value

    return Severity.LOW.value


def detect_violations(
    consent_forms: List[Dict[str, Any]],
    medical_orders: List[Dict[str, Any]],
    rules_by_form: Optional[Dict[str, List[Dict[str, Any]]]] = None
) -> List[Violation]:
    """
    主检测函数：批量检测违规

    Args:
        consent_forms: 同意书列表
        medical_orders: 医嘱列表
        rules_by_form: 已解析的规则（如果为 None 则重新解析）

    Returns:
        违规列表
    """
    try:
        from consent_parser import parse_consent_form, ConsentRule
    except ModuleNotFoundError:
        from src.consent_parser import parse_consent_form, ConsentRule

    # 空数据处理
    if not consent_forms or not isinstance(consent_forms, list):
        consent_forms = []
    if not medical_orders or not isinstance(medical_orders, list):
        medical_orders = []

    # 如果没有提供预解析的规则，则重新解析
    if rules_by_form is None:
        rules_by_form = {}
        for form in consent_forms:
            if not isinstance(form, dict):
                continue
            form_id = form.get("form_id", "") or ""
            if not form_id:
                continue
            rules = parse_consent_form(form)
            rules_by_form[form_id] = [r.to_dict() for r in rules]

    # 按患者分组同意书
    forms_by_patient: Dict[str, List[Dict[str, Any]]] = {}
    for form in consent_forms:
        if not isinstance(form, dict):
            continue
        patient_id = form.get("patient_id", "") or ""
        if not patient_id:
            continue
        if patient_id not in forms_by_patient:
            forms_by_patient[patient_id] = []
        forms_by_patient[patient_id].append(form)

    all_violations = []
    violation_counter = 1

    # 按患者分组医嘱
    orders_by_patient: Dict[str, List[Dict[str, Any]]] = {}
    for order in medical_orders:
        if not isinstance(order, dict):
            continue
        patient_id = order.get("patient_id", "") or ""
        if not patient_id:
            continue
        if patient_id not in orders_by_patient:
            orders_by_patient[patient_id] = []
        orders_by_patient[patient_id].append(order)

    # 遍历每条医嘱，检查违规
    for order in medical_orders:
        if not isinstance(order, dict):
            continue
        patient_id = order.get("patient_id", "") or ""
        order_id = order.get("order_id", "")

        # 找到该患者的所有同意书
        patient_forms = forms_by_patient.get(patient_id, [])

        for form in patient_forms:
            if not isinstance(form, dict):
                continue
            form_id = form.get("form_id", "") or ""
            consent_items = form.get("consent_items") or []

            # 获取该同意书的规则
            form_rules_data = rules_by_form.get(form_id, []) or []

            # 为每个同意书条款创建规则对象进行检测
            for rule_data in form_rules_data:
                if not isinstance(rule_data, dict):
                    continue
                rule = ConsentRule(**rule_data)

                # 跳过不相关的操作类型
                order_type = order.get("order_type", "") or ""
                if rule.item_type and rule.item_type not in order_type:
                    # 检查关键词匹配
                    order_action = order.get("action", "") or ""
                    if rule.item_type not in order_action and order_action not in rule.item_type:
                        continue

                # 1. 检查范围违规
                scope_violation = check_scope_violation(rule, order, patient_forms)
                if scope_violation:
                    scope_violation.violation_id = f"vio_{violation_counter:04d}"
                    violation_counter += 1
                    all_violations.append(scope_violation)

                # 2. 检查时间窗口违规
                time_violation = check_time_window_violation(rule, order)
                if time_violation:
                    time_violation.violation_id = f"vio_{violation_counter:04d}"
                    violation_counter += 1
                    all_violations.append(time_violation)

                # 3. 检查途径违规
                route_violation = check_route_violation(rule, order)
                if route_violation:
                    route_violation.violation_id = f"vio_{violation_counter:04d}"
                    violation_counter += 1
                    all_violations.append(route_violation)

                # 4. 检查剂量违规
                dosage_violation = check_dosage_violation(rule, order)
                if dosage_violation:
                    dosage_violation.violation_id = f"vio_{violation_counter:04d}"
                    violation_counter += 1
                    all_violations.append(dosage_violation)

    # 5. 检查多同意书矛盾
    for patient_id in forms_by_patient.keys():
        # 重建 ConsentRule 对象列表
        patient_rules: Dict[str, List[ConsentRule]] = {}
        for form in forms_by_patient.get(patient_id, []):
            if not isinstance(form, dict):
                continue
            form_id = form.get("form_id", "") or ""
            patient_rules[form_id] = []
            for rule_data in rules_by_form.get(form_id, []) or []:
                if isinstance(rule_data, dict):
                    patient_rules[form_id].append(ConsentRule(**rule_data))

        conflicts = check_multi_consent_conflict(
            patient_id,
            forms_by_patient,
            patient_rules
        )
        for conflict in conflicts:
            conflict.violation_id = f"vio_{violation_counter:04d}"
            violation_counter += 1
            all_violations.append(conflict)

    return all_violations


def violations_to_dict(violations: List[Violation]) -> List[Dict[str, Any]]:
    """将违规列表转换为字典格式"""
    return [v.to_dict() for v in violations]


def filter_violations_by_severity(
    violations: List[Violation],
    severity: str
) -> List[Violation]:
    """按严重程度筛选违规"""
    return [v for v in violations if v.severity == severity]


def filter_violations_by_patient(
    violations: List[Violation],
    patient_id: str
) -> List[Violation]:
    """按患者筛选违规"""
    return [v for v in violations if v.patient_id == patient_id]


def filter_violations_by_type(
    violations: List[Violation],
    violation_type: str
) -> List[Violation]:
    """按类型筛选违规"""
    return [v for v in violations if v.violation_type == violation_type]


# ============ pytest 单元测试 ============

def test_parse_dosage():
    """测试剂量解析"""
    assert parse_dosage("6g") == 6.0
    assert parse_dosage("100mg") == 0.1
    assert parse_dosage("2单位") == 2.0
    assert parse_dosage("50ml") == 50.0
    print("test_parse_dosage PASSED")


def test_normalize_action_text():
    """测试文本标准化"""
    assert "腹腔镜胆囊切除术" in normalize_action_text("腹腔镜 胆囊 切除术")
    assert "全身麻醉" in normalize_action_text("全身 麻醉")
    print("test_normalize_action_text PASSED")


def test_is_action_matched():
    """测试操作匹配"""
    assert is_action_matched("腹腔镜胆囊切除术", ["腹腔镜胆囊切除术", "开腹胆囊切除术"])
    assert is_action_matched("胃癌根治术", ["胃部手术"])
    print("test_is_action_matched PASSED")


def test_check_scope_violation():
    """测试范围违规检测"""
    rule = ConsentRule(
        rule_id="rule_001",
        form_id="CF-SURG-0001",
        item_type="手术",
        allowed_actions=["腹腔镜胆囊切除术", "阑尾切除术"],
        forbidden_actions=["胃切除术"],
        scope_conditions={"body_part": "腹部"},
        time_window={},
        keywords=[],
        raw_text=""
    )

    # 测试禁止操作
    order = {
        "order_id": "ORD-001",
        "patient_id": "P000001",
        "patient_name": "张三",
        "order_type": "手术",
        "action": "胃切除术",
        "start_time": "2024-01-15T10:00:00",
        "department": "胃肠外科"
    }

    violation = check_scope_violation(rule, order, [])
    assert violation is not None
    assert violation.violation_type == ViolationType.FORBIDDEN.value
    print("test_check_scope_violation PASSED")


def test_check_time_window_violation():
    """测试时间窗口违规检测"""
    rule = ConsentRule(
        rule_id="rule_002",
        form_id="CF-SURG-0002",
        item_type="手术",
        allowed_actions=["阑尾切除术"],
        forbidden_actions=[],
        scope_conditions={},
        time_window={
            "effective": "2024-01-01T08:00:00",
            "expiry": "2024-01-08T08:00:00"
        },
        keywords=[],
        raw_text=""
    )

    # 测试过期操作
    order = {
        "order_id": "ORD-002",
        "patient_id": "P000002",
        "patient_name": "李四",
        "order_type": "手术",
        "action": "阑尾切除术",
        "start_time": "2024-01-15T10:00:00"
    }

    violation = check_time_window_violation(rule, order)
    assert violation is not None
    assert violation.violation_type == ViolationType.TIME_WINDOW.value
    print("test_check_time_window_violation PASSED")


def test_get_violation_severity():
    """测试严重程度评估"""
    assert get_violation_severity(ViolationType.FORBIDDEN.value, 1) == Severity.HIGH.value
    assert get_violation_severity(ViolationType.BODY_PART.value, 1) == Severity.HIGH.value
    assert get_violation_severity(ViolationType.SCOPE.value, 1) == Severity.LOW.value
    assert get_violation_severity(ViolationType.SCOPE.value, 3) == Severity.MEDIUM.value
    print("test_get_violation_severity PASSED")


# ============ 边界情况单元测试 ============

def test_parse_dosage_edge_cases():
    """测试剂量解析边界情况"""
    # 空字符串
    assert parse_dosage("") is None

    # None
    assert parse_dosage(None) is None

    # 空白字符串
    assert parse_dosage("   ") is None

    # 负数剂量
    assert parse_dosage("-5g") is None

    # 无效格式
    assert parse_dosage("abc") is None

    # 正常解析
    assert parse_dosage("6g") == 6.0
    assert parse_dosage("100mg") == 0.1

    print("test_parse_dosage_edge_cases PASSED")


def test_check_scope_violation_edge_cases():
    """测试范围违规检测边界情况"""
    # 空 rule
    violation = check_scope_violation(None, {}, [])
    assert violation is None

    # 空 order
    rule = ConsentRule(
        rule_id="rule_001",
        form_id="CF-001",
        item_type="手术",
        allowed_actions=["测试"],
        forbidden_actions=[],
        scope_conditions={},
        time_window={},
        keywords=[],
        raw_text=""
    )
    violation = check_scope_violation(rule, None, [])
    assert violation is None

    print("test_check_scope_violation_edge_cases PASSED")


def test_check_time_window_violation_edge_cases():
    """测试时间窗口违规检测边界情况"""
    # 空数据
    violation = check_time_window_violation(None, {})
    assert violation is None

    rule = ConsentRule(
        rule_id="rule_001",
        form_id="CF-001",
        item_type="手术",
        allowed_actions=["测试"],
        forbidden_actions=[],
        scope_conditions={},
        time_window={},
        keywords=[],
        raw_text=""
    )
    violation = check_time_window_violation(rule, None)
    assert violation is None

    # 无 start_time
    violation = check_time_window_violation(rule, {"order_id": "ORD-001"})
    assert violation is None

    # 无效日期格式
    violation = check_time_window_violation(rule, {"start_time": "invalid-date"})
    assert violation is None

    print("test_check_time_window_violation_edge_cases PASSED")


def test_check_route_violation_edge_cases():
    """测试途径违规检测边界情况"""
    # 空数据
    violation = check_route_violation(None, {})
    assert violation is None

    rule = ConsentRule(
        rule_id="rule_001",
        form_id="CF-001",
        item_type="手术",
        allowed_actions=["测试"],
        forbidden_actions=[],
        scope_conditions={},
        time_window={},
        keywords=[],
        raw_text=""
    )
    violation = check_route_violation(rule, None)
    assert violation is None

    # 无 route
    violation = check_route_violation(rule, {"order_id": "ORD-001"})
    assert violation is None

    print("test_check_route_violation_edge_cases PASSED")


def test_check_dosage_violation_edge_cases():
    """测试剂量违规检测边界情况"""
    # 空数据
    violation = check_dosage_violation(None, {})
    assert violation is None

    rule = ConsentRule(
        rule_id="rule_001",
        form_id="CF-001",
        item_type="手术",
        allowed_actions=["测试"],
        forbidden_actions=[],
        scope_conditions={},
        time_window={},
        keywords=[],
        raw_text=""
    )
    violation = check_dosage_violation(rule, None)
    assert violation is None

    # 无 dosage
    violation = check_dosage_violation(rule, {"order_id": "ORD-001"})
    assert violation is None

    print("test_check_dosage_violation_edge_cases PASSED")


def test_detect_violations_edge_cases():
    """测试主检测函数边界情况"""
    # 空同意书列表
    violations = detect_violations([], [{"order_id": "ORD-001"}])
    assert violations == []

    # 空医嘱列表
    violations = detect_violations([{"form_id": "CF-001"}], [])
    assert violations == []

    # 全部为空
    violations = detect_violations(None, None)
    assert violations == []

    # 包含无效数据的列表
    violations = detect_violations([None, {}], [None, {}])
    assert isinstance(violations, list)

    print("test_detect_violations_edge_cases PASSED")


def test_edge_cases():
    """运行所有边界情况测试"""
    test_parse_dosage_edge_cases()
    test_check_scope_violation_edge_cases()
    test_check_time_window_violation_edge_cases()
    test_check_route_violation_edge_cases()
    test_check_dosage_violation_edge_cases()
    test_detect_violations_edge_cases()
    print("All edge case tests passed!")


if __name__ == "__main__":
    print("Running rules engine unit tests...")
    test_parse_dosage()
    test_normalize_action_text()
    test_is_action_matched()
    test_check_scope_violation()
    test_check_time_window_violation()
    test_get_violation_severity()
    # 边界情况测试
    test_edge_cases()
    print("\nAll tests passed!")