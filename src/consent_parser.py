"""
同意书解析引擎
将自然语言同意书条款解析为结构化规则
"""

import re
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict, field
from enum import Enum


class ViolationType(Enum):
    """违规类型枚举"""
    SCOPE = "scope"  # 范围违规
    FORBIDDEN = "forbidden"  # 禁止操作
    TIME_WINDOW = "time_window"  # 时间窗口违规
    ROUTE = "route"  # 途径违规
    DOSAGE = "dosage"  # 剂量违规
    BODY_PART = "body_part"  # 部位违规


class ItemType(Enum):
    """操作类型枚举"""
    SURGERY = "手术"
    ANESTHESIA = "麻醉"
    INVASIVE = "有创操作"
    BLOOD = "输血"
    SPECIAL_EXAM = "特殊检查"
    MEDICATION = "用药"
    UNKNOWN = "未知"


@dataclass
class ConsentRule:
    """同意书规则结构"""
    rule_id: str
    form_id: str
    item_type: str  # 手术/麻醉/有创操作/输血/特殊检查
    allowed_actions: List[str]  # 允许的操作列表
    forbidden_actions: List[str]  # 禁止的操作列表
    scope_conditions: Dict[str, Any]  # 范围条件
    time_window: Dict[str, Any]  # 时间窗口
    keywords: List[str] = field(default_factory=list)  # 提取的关键词
    raw_text: str = ""  # 原始条款文本

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ConsentTemplate:
    """同意书模板结构"""
    template_id: str
    form_type: str  # 手术知情同意书/麻醉知情同意书/有创操作知情同意书
    item_type: str  # 条款类型
    patterns: List[Dict[str, str]]  # 匹配模式列表
    default_scope: Dict[str, Any] = field(default_factory=dict)  # 默认范围

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# 预定义同意书模板
DEFAULT_TEMPLATES = [
    ConsentTemplate(
        template_id="tpl_surgery_001",
        form_type="手术知情同意书",
        item_type="手术",
        patterns=[
            {"type": "allow", "pattern": r"同意进行(.+?)(?:手术|操作)", "description": "允许的手术"},
            {"type": "scope", "pattern": r"仅限于(.+?)[，,。]", "description": "手术范围限制"},
            {"type": "scope", "pattern": r"部位[是为]*(.+?)[，,。]", "description": "手术部位"},
            {"type": "forbid", "pattern": r"禁止(.+?)[，,。]", "description": "禁止项目"},
        ],
        default_scope={"max_duration_hours": 4, "emergency_only": False}
    ),
    ConsentTemplate(
        template_id="tpl_anesthesia_001",
        form_type="麻醉知情同意书",
        item_type="麻醉",
        patterns=[
            {"type": "allow", "pattern": r"同意进行(.+?)麻醉", "description": "允许的麻醉方式"},
            {"type": "scope", "pattern": r"仅限(.+?)[，,。]", "description": "麻醉范围限制"},
            {"type": "scope", "pattern": r"方法[是为]*(.+?)[，,。]", "description": "麻醉方法"},
            {"type": "allow", "pattern": r"(全身麻醉|硬膜外麻醉|局部麻醉|神经阻滞)", "description": "麻醉类型"},
        ],
        default_scope={"max_duration_hours": 6}
    ),
    ConsentTemplate(
        template_id="tpl_invasive_001",
        form_type="有创操作知情同意书",
        item_type="有创操作",
        patterns=[
            {"type": "allow", "pattern": r"同意进行(.+?)(?:操作|穿刺|检查)", "description": "允许的操作"},
            {"type": "scope", "pattern": r"部位[是为]*(.+?)[，,。]", "description": "操作部位"},
            {"type": "scope", "pattern": r"仅限于(.+?)[，,。]", "description": "操作范围"},
            {"type": "forbid", "pattern": r"禁止(.+?)[，,。]", "description": "禁止项目"},
        ],
        default_scope={"max_attempts": 2}
    ),
]


def load_consent_templates(file_path: Optional[str] = None) -> List[ConsentTemplate]:
    """
    从 YAML/JSON 文件加载同意书模板定义

    Args:
        file_path: 模板文件路径，如果为 None 则使用内置模板

    Returns:
        同意书模板列表
    """
    if file_path is None:
        return DEFAULT_TEMPLATES.copy()

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            if file_path.endswith('.json'):
                data = json.load(f)
            else:
                import yaml
                data = yaml.safe_load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"模板文件不存在: {file_path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"模板文件 JSON 格式错误: {file_path}, 错误: {e}")
    except ImportError:
        raise ImportError("pyyaml 库未安装，无法解析 YAML 文件")
    except Exception as e:
        raise ValueError(f"加载模板文件失败: {file_path}, 错误: {e}")

    if not isinstance(data, list):
        raise ValueError(f"模板文件格式错误: 期望列表格式, 实际: {type(data)}")

    templates = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"模板第 {i+1} 项格式错误: 期望字典格式")
        try:
            templates.append(ConsentTemplate(
                template_id=item["template_id"],
                form_type=item["form_type"],
                item_type=item["item_type"],
                patterns=item.get("patterns", []),
                default_scope=item.get("default_scope", {})
            ))
        except KeyError as e:
            raise ValueError(f"模板第 {i+1} 项缺少必要字段: {e}")

    return templates


def extract_keywords(text: str) -> Tuple[List[str], Dict[str, Any]]:
    """
    使用正则提取同意书文本中的约束关键词

    Args:
        text: 同意书条款文本

    Returns:
        (提取的关键词列表, 约束条件字典)
    """
    keywords = []
    constraints = {}

    # 空数据处理
    if not text or not isinstance(text, str):
        return keywords, constraints

    # 提取「仅限于XXX」模式
    limited_pattern = re.compile(r'仅限于([^，。,]+)')
    matches = limited_pattern.findall(text)
    for match in matches:
        keywords.append(f"仅限于:{match}")
        constraints["limited_to"] = match.strip()

    # 提取「禁止XXX」模式
    forbid_pattern = re.compile(r'禁止([^，。,]+)')
    matches = forbid_pattern.findall(text)
    for match in matches:
        keywords.append(f"禁止:{match}")
        constraints.setdefault("forbidden", []).append(match.strip())

    # 提取「不超过XXX」模式
    max_pattern = re.compile(r'不超过([^，。,]+)')
    matches = max_pattern.findall(text)
    for match in matches:
        keywords.append(f"不超过:{match}")
        constraints["max_limit"] = match.strip()

    # 提取「仅限于XXX部位」模式
    body_pattern = re.compile(r'(?:部位|位置)[是为]*(.+?)[，,。]')
    matches = body_pattern.findall(text)
    for match in matches:
        if match:
            keywords.append(f"部位:{match}")
            constraints["body_part"] = match.strip()

    # 提取「剂量XXX」模式
    dosage_pattern = re.compile(r'剂量?([^，。,。\d]+)', re.IGNORECASE)
    matches = dosage_pattern.findall(text)
    for match in matches:
        if match.strip():
            keywords.append(f"剂量:{match}")
            constraints["dosage_info"] = match.strip()

    # 提取「途径XXX」模式
    route_pattern = re.compile(r'(?:途径|给药方式|注射方式)[是为]*(.+?)[，。,]')
    matches = route_pattern.findall(text)
    for match in matches:
        keywords.append(f"途径:{match}")
        constraints["route"] = match.strip()

    # 提取「时间/期间XXX」模式
    time_pattern = re.compile(r'(?:时间|期间|有效期)[是为]*(.+?)[，。,]')
    matches = time_pattern.findall(text)
    for match in matches:
        keywords.append(f"时间:{match}")
        constraints["time_info"] = match.strip()

    return keywords, constraints


def normalize_rule(
    form_id: str,
    item: Dict[str, Any],
    keywords: List[str],
    constraints: Dict[str, Any],
    templates: List[ConsentTemplate]
) -> ConsentRule:
    """
    将解析结果标准化为 ConsentRule

    Args:
        form_id: 同意书ID
        item: 同意书条款数据
        keywords: 提取的关键词
        constraints: 约束条件字典
        templates: 匹配模板列表

    Returns:
        标准化的 ConsentRule
    """
    item_type = item.get("item_type", "未知")
    allowed_action = item.get("allowed_action", "")
    scope = item.get("scope", {})

    # 根据 item_type 查找匹配模板
    matched_template = None
    for template in templates:
        if template.item_type == item_type:
            matched_template = template
            break

    # 构建允许操作列表
    allowed_actions = [allowed_action] if allowed_action else []

    # 构建禁止操作列表
    forbidden_actions = constraints.get("forbidden", [])

    # 构建时间窗口
    effective_time = item.get("effective_time", "")
    expiry_time = item.get("expiry_time", "")
    time_window = {}
    if effective_time:
        time_window["effective"] = effective_time
    if expiry_time:
        time_window["expiry"] = expiry_time

    # 合并 scope 和 constraints
    merged_scope = {**scope}
    for key, value in constraints.items():
        if key not in ["forbidden"]:
            if key not in merged_scope:
                merged_scope[key] = value

    # 生成规则ID
    rule_id = f"rule_{form_id}_{item_type}_{len(keywords)}"

    return ConsentRule(
        rule_id=rule_id,
        form_id=form_id,
        item_type=item_type,
        allowed_actions=allowed_actions,
        forbidden_actions=forbidden_actions,
        scope_conditions=merged_scope,
        time_window=time_window,
        keywords=keywords,
        raw_text=item.get("raw_text", "")
    )


def parse_consent_item(
    item: Dict[str, Any],
    form_id: str,
    templates: Optional[List[ConsentTemplate]] = None
) -> List[ConsentRule]:
    """
    解析单个同意书条款，提取规则

    Args:
        item: 同意书条款数据
        form_id: 同意书ID
        templates: 同意书模板列表

    Returns:
        提取的规则列表
    """
    if templates is None:
        templates = DEFAULT_TEMPLATES.copy()

    # 空数据处理
    if not item or not isinstance(item, dict):
        return []

    rules = []

    item_type = item.get("item_type", "未知") or "未知"
    allowed_action = item.get("allowed_action", "") or ""
    scope = item.get("scope") or {}

    # 构建原始文本用于关键词提取
    raw_text = f"{item_type}：{allowed_action}"
    if scope and isinstance(scope, dict):
        for key, value in scope.items():
            raw_text += f"，{key}为{value}"
    item["raw_text"] = raw_text

    # 提取关键词和约束
    keywords, constraints = extract_keywords(raw_text)

    # 如果有模板，尝试匹配更多模式
    for template in templates:
        if template.item_type == item_type:
            for pattern_def in template.patterns:
                pattern = pattern_def["pattern"]
                matches = re.findall(pattern, raw_text)
                for match in matches:
                    if match and match.strip():
                        if pattern_def["type"] == "forbid":
                            constraints.setdefault("forbidden", []).append(match.strip())

    # 为每个允许的操作创建规则
    if allowed_action:
        rule = normalize_rule(form_id, item, keywords, constraints, templates)
        rules.append(rule)
    else:
        rule = normalize_rule(form_id, item, keywords, constraints, templates)
        rules.append(rule)

    return rules


def parse_consent_form(
    form: Dict[str, Any],
    templates: Optional[List[ConsentTemplate]] = None
) -> List[ConsentRule]:
    """
    批量解析整个同意书

    Args:
        form: 同意书数据
        templates: 同意书模板列表

    Returns:
        规则列表
    """
    if templates is None:
        templates = DEFAULT_TEMPLATES.copy()

    # 空数据处理
    if not form or not isinstance(form, dict):
        return []

    # 支持 ConsentForm dataclass 或 dict
    if hasattr(form, "to_dict"):
        form = form.to_dict()

    form_id = form.get("form_id", "") or ""
    consent_items = form.get("consent_items") or []

    # 空同意书处理
    if not consent_items:
        return []

    all_rules = []
    for item in consent_items:
        rules = parse_consent_item(item, form_id, templates)
        all_rules.extend(rules)

    return all_rules


def parse_multiple_forms(
    forms: List[Dict[str, Any]],
    templates: Optional[List[ConsentTemplate]] = None
) -> Dict[str, List[ConsentRule]]:
    """
    批量解析多份同意书

    Args:
        forms: 同意书列表
        templates: 同意书模板列表

    Returns:
        以 form_id 为键的规则字典
    """
    if templates is None:
        templates = DEFAULT_TEMPLATES.copy()

    # 空数据处理
    if not forms or not isinstance(forms, list):
        return {}

    result = {}
    for form in forms:
        form_id = form.get("form_id", "") if isinstance(form, dict) else ""
        if not form_id:
            continue
        rules = parse_consent_form(form, templates)
        result[form_id] = rules

    return result


def rules_to_dict(rules: List[ConsentRule]) -> List[Dict[str, Any]]:
    """将规则列表转换为字典格式"""
    return [rule.to_dict() for rule in rules]


# ============ pytest 单元测试 ============

def test_extract_keywords():
    """测试关键词提取"""
    text = "仅限于腹部手术，禁止胃切除术，剂量不超过2g"
    keywords, constraints = extract_keywords(text)

    assert "仅限于:腹部手术" in keywords
    assert "禁止:胃切除术" in keywords
    assert "不超过:2g" in keywords
    assert constraints["limited_to"] == "腹部手术"
    assert "胃切除术" in constraints["forbidden"]
    assert constraints["max_limit"] == "2g"
    print("test_extract_keywords PASSED")


def test_parse_consent_item():
    """测试单条款解析"""
    item = {
        "item_type": "手术",
        "allowed_action": "腹腔镜胆囊切除术",
        "scope": {"body_part": "腹部", "duration_minutes": 120}
    }

    rules = parse_consent_item(item, "CF-TEST-001")

    assert len(rules) == 1
    assert rules[0].item_type == "手术"
    assert "腹腔镜胆囊切除术" in rules[0].allowed_actions
    assert rules[0].form_id == "CF-TEST-001"
    print("test_parse_consent_item PASSED")


def test_parse_consent_form():
    """测试整份同意书解析"""
    form = {
        "form_id": "CF-SURG-0001",
        "patient_id": "P000001",
        "form_type": "手术知情同意书",
        "effective_time": "2024-01-01T08:00:00",
        "expiry_time": "2024-01-08T08:00:00",
        "consent_items": [
            {
                "item_type": "手术",
                "allowed_action": "腹腔镜胆囊切除术",
                "scope": {"body_part": "腹部", "duration_minutes": 120}
            },
            {
                "item_type": "麻醉",
                "allowed_action": "全身麻醉",
                "scope": {"method": "气管插管全麻"}
            }
        ]
    }

    rules = parse_consent_form(form)

    assert len(rules) == 2
    assert any(r.item_type == "手术" for r in rules)
    assert any(r.item_type == "麻醉" for r in rules)
    print("test_parse_consent_form PASSED")


def test_parse_multiple_forms():
    """测试多份同意书解析"""
    forms = [
        {
            "form_id": "CF-SURG-0001",
            "consent_items": [
                {"item_type": "手术", "allowed_action": "胆囊切除术", "scope": {}}
            ]
        },
        {
            "form_id": "CF-ANES-0001",
            "consent_items": [
                {"item_type": "麻醉", "allowed_action": "全麻", "scope": {}}
            ]
        }
    ]

    result = parse_multiple_forms(forms)

    assert "CF-SURG-0001" in result
    assert "CF-ANES-0001" in result
    assert len(result["CF-SURG-0001"]) == 1
    assert len(result["CF-ANES-0001"]) == 1
    print("test_parse_multiple_forms PASSED")


def test_normalize_rule():
    """测试规则标准化"""
    item = {
        "item_type": "手术",
        "allowed_action": "阑尾切除术",
        "scope": {"body_part": "右下腹"}
    }
    keywords = ["仅限于:阑尾手术"]
    constraints = {"limited_to": "阑尾手术", "forbidden": ["胃切除术"]}

    rule = normalize_rule("CF-TEST-001", item, keywords, constraints, DEFAULT_TEMPLATES)

    assert rule.form_id == "CF-TEST-001"
    assert rule.item_type == "手术"
    assert "阑尾切除术" in rule.allowed_actions
    assert "胃切除术" in rule.forbidden_actions
    assert rule.scope_conditions["body_part"] == "右下腹"
    print("test_normalize_rule PASSED")


# ============ 边界情况单元测试 ============

def test_extract_keywords_edge_cases():
    """测试关键词提取边界情况"""
    # 空字符串
    keywords, constraints = extract_keywords("")
    assert keywords == []
    assert constraints == {}

    # None
    keywords, constraints = extract_keywords(None)
    assert keywords == []
    assert constraints == {}

    # 无约束文本
    keywords, constraints = extract_keywords("这是一段普通文本")
    assert keywords == []
    assert constraints == {}

    print("test_extract_keywords_edge_cases PASSED")


def test_parse_consent_item_edge_cases():
    """测试单条款解析边界情况"""
    # 空字典
    rules = parse_consent_item({}, "CF-TEST-001")
    assert rules == []

    # None
    rules = parse_consent_item(None, "CF-TEST-001")
    assert rules == []

    # 空 item_type
    rules = parse_consent_item({"item_type": "", "allowed_action": "测试"}, "CF-TEST-001")
    assert len(rules) == 1

    # 空 allowed_action
    rules = parse_consent_item({"item_type": "手术", "allowed_action": ""}, "CF-TEST-001")
    assert len(rules) == 1

    # 无 scope
    rules = parse_consent_item({"item_type": "手术", "allowed_action": "测试"}, "CF-TEST-001")
    assert len(rules) == 1

    print("test_parse_consent_item_edge_cases PASSED")


def test_parse_consent_form_edge_cases():
    """测试整份同意书解析边界情况"""
    # 空字典
    rules = parse_consent_form({})
    assert rules == []

    # None
    rules = parse_consent_form(None)
    assert rules == []

    # 空 consent_items
    rules = parse_consent_form({"form_id": "CF-001", "consent_items": []})
    assert rules == []

    # consent_items 为 None
    rules = parse_consent_form({"form_id": "CF-001", "consent_items": None})
    assert rules == []

    # 缺少 form_id
    rules = parse_consent_form({"consent_items": [{"item_type": "手术", "allowed_action": "测试"}]})
    assert len(rules) == 1

    print("test_parse_consent_form_edge_cases PASSED")


def test_parse_multiple_forms_edge_cases():
    """测试多份同意书解析边界情况"""
    # 空列表
    result = parse_multiple_forms([])
    assert result == {}

    # None
    result = parse_multiple_forms(None)
    assert result == {}

    # 包含无效项的列表
    forms = [
        None,
        {},
        {"form_id": "CF-001", "consent_items": []},
        {"form_id": "CF-002", "consent_items": [{"item_type": "手术", "allowed_action": "阑尾切除术"}]}
    ]
    result = parse_multiple_forms(forms)
    assert "CF-001" in result
    assert "CF-002" in result

    print("test_parse_multiple_forms_edge_cases PASSED")


def test_edge_cases():
    """运行所有边界情况测试"""
    test_extract_keywords_edge_cases()
    test_parse_consent_item_edge_cases()
    test_parse_consent_form_edge_cases()
    test_parse_multiple_forms_edge_cases()
    print("All edge case tests passed!")


if __name__ == "__main__":
    print("Running consent parser unit tests...")
    test_extract_keywords()
    test_parse_consent_item()
    test_parse_consent_form()
    test_parse_multiple_forms()
    test_normalize_rule()
    # 边界情况测试
    test_edge_cases()
    print("\nAll tests passed!")