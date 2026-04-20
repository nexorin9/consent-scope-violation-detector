"""
数据适配层模块
模拟生成符合医院实际格式的同意书 JSON 和 HIS 医嘱数据，供引擎测试使用。
"""

import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict, field


@dataclass
class ConsentItem:
    """同意书条款结构"""
    item_type: str  # e.g., "手术", "麻醉", "有创操作", "输血", "特殊检查"
    allowed_action: str  # 允许的操作
    scope: Dict[str, Any]  # 范围约束
    constraints: Dict[str, Any] = field(default_factory=dict)  # 额外约束

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ConsentForm:
    """知情同意书结构"""
    form_id: str
    patient_id: str
    patient_name: str
    form_type: str  # 手术知情同意书 / 麻醉知情同意书 / 有创操作知情同意书
    effective_time: str  # ISO 格式时间
    consent_items: List[ConsentItem] = field(default_factory=list)
    expiry_time: Optional[str] = None  # 可选过期时间
    signatures: List[Dict[str, str]] = field(default_factory=list)
    department: str = ""
    doctor_name: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "form_id": self.form_id,
            "patient_id": self.patient_id,
            "patient_name": self.patient_name,
            "form_type": self.form_type,
            "consent_items": [item.to_dict() for item in self.consent_items],
            "effective_time": self.effective_time,
            "expiry_time": self.expiry_time,
            "signatures": self.signatures,
            "department": self.department,
            "doctor_name": self.doctor_name
        }


@dataclass
class MedicalOrder:
    """医疗医嘱结构"""
    order_id: str
    patient_id: str
    patient_name: str
    order_type: str  # 手术 / 麻醉 / 有创操作 / 输血 / 检查 / 护理
    action: str  # 具体操作
    start_time: str  # ISO 格式时间
    drug_name: Optional[str] = None  # 药品名称（如果有）
    dosage: Optional[str] = None  # 剂量
    route: Optional[str] = None  # 途径
    department: str = ""
    ordered_by: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order_id": self.order_id,
            "patient_id": self.patient_id,
            "patient_name": self.patient_name,
            "order_type": self.order_type,
            "action": self.action,
            "drug_name": self.drug_name,
            "dosage": self.dosage,
            "route": self.route,
            "start_time": self.start_time,
            "department": self.department,
            "ordered_by": self.ordered_by
        }


def generate_patient_ids(count: int = 10) -> List[str]:
    """生成模拟患者ID列表"""
    return [f"P{str(i).zfill(6)}" for i in range(1, count + 1)]


def generate_patient_names(count: int = 10) -> List[str]:
    """生成模拟患者姓名"""
    surnames = ["张", "王", "李", "刘", "陈", "杨", "黄", "赵", "周", "吴"]
    given_names = ["伟", "芳", "娜", "秀英", "敏", "静", "丽", "强", "磊", "军"]
    return [f"{random.choice(surnames)}{random.choice(given_names)}" for _ in range(count)]


def simulate_consent_forms() -> List[ConsentForm]:
    """
    模拟生成3类同意书（手术/麻醉/有创操作）各含多种 consent_items
    """
    base_time = datetime.now()
    patient_ids = generate_patient_ids(10)
    patient_names = generate_patient_names(10)
    forms = []

    # 1. 手术知情同意书模板
    surgery_types = [
        ("腹腔镜胆囊切除术", "腹腔镜", "LC"),
        ("阑尾切除术", "开腹", "OPEN"),
        ("甲状腺部分切除术", "颈部", "NECK"),
    ]

    for i, (surgery_name, body_part, surgery_code) in enumerate(surgery_types * 3):
        patient_id = patient_ids[i]
        patient_name = patient_names[i]
        form_time = base_time - timedelta(days=random.randint(0, 30))

        consent_items = [
            ConsentItem(
                item_type="手术",
                allowed_action=f"{surgery_name}",
                scope={
                    "body_part": body_part,
                    "duration_minutes": random.randint(30, 180),
                    "anesthesia_type": random.choice(["全麻", "硬膜外", "局麻"])
                },
                constraints={
                    "max_dosage": None,
                    "emergency_only": False
                }
            ),
            ConsentItem(
                item_type="麻醉",
                allowed_action="全身麻醉",
                scope={
                    "method": random.choice(["静脉全麻", "气管插管全麻"]),
                    "backup_method": "硬膜外麻醉"
                },
                constraints={}
            ),
            ConsentItem(
                item_type="输血",
                allowed_action="术中备血",
                scope={
                    "blood_type": "O型" if i % 3 == 0 else "同型",
                    "units": 2
                },
                constraints={"autologous_only": i % 2 == 0}
            ),
            ConsentItem(
                item_type="有创操作",
                allowed_action="腹腔引流管置入",
                scope={"location": "腹腔", "duration_days": 3},
                constraints={}
            )
        ]

        forms.append(ConsentForm(
            form_id=f"CF-SURG-{str(i+1).zfill(4)}",
            patient_id=patient_id,
            patient_name=patient_name,
            form_type="手术知情同意书",
            consent_items=consent_items,
            effective_time=form_time.isoformat(),
            expiry_time=(form_time + timedelta(days=7)).isoformat(),
            signatures=[
                {"type": "patient", "time": form_time.isoformat(), "status": "signed"},
                {"type": "doctor", "time": form_time.isoformat(), "status": "signed"}
            ],
            department=random.choice(["肝胆外科", "胃肠外科", "甲状腺外科"]),
            doctor_name=random.choice(["张医生", "李医生", "王医生"])
        ))

    # 2. 麻醉知情同意书模板
    anesthesia_types = [
        ("硬膜外麻醉", "腰椎L2-3"),
        ("全身麻醉", "气管插管"),
        ("神经阻滞麻醉", "臂丛神经"),
    ]

    for i, (anesthesia_name, method) in enumerate(anesthesia_types * 3):
        idx = i + 9  # 避免与上面的 form_id 冲突
        patient_id = patient_ids[idx % 10]
        patient_name = patient_names[idx % 10]
        form_time = base_time - timedelta(days=random.randint(0, 30))

        consent_items = [
            ConsentItem(
                item_type="麻醉",
                allowed_action=anesthesia_name,
                scope={
                    "method": method,
                    "duration_minutes": random.randint(60, 240)
                },
                constraints={
                    "emergency_conversion": random.choice([True, False])
                }
            ),
            ConsentItem(
                item_type="有创操作",
                allowed_action="中心静脉穿刺置管",
                scope={"location": "锁骨下静脉", "duration_hours": 24},
                constraints={}
            )
        ]

        forms.append(ConsentForm(
            form_id=f"CF-ANES-{str(i+1).zfill(4)}",
            patient_id=patient_id,
            patient_name=patient_name,
            form_type="麻醉知情同意书",
            consent_items=consent_items,
            effective_time=form_time.isoformat(),
            expiry_time=(form_time + timedelta(days=1)).isoformat(),
            signatures=[
                {"type": "patient", "time": form_time.isoformat(), "status": "signed"},
                {"type": "anesthesiologist", "time": form_time.isoformat(), "status": "signed"}
            ],
            department="麻醉手术科",
            doctor_name=random.choice(["赵医生", "刘医生", "陈医生"])
        ))

    # 3. 有创操作知情同意书模板
    invasive_types = [
        ("胸腔穿刺", "胸腔"),
        ("腹腔穿刺", "腹腔"),
        ("骨髓穿刺", "髂骨"),
        ("腰椎穿刺", "腰椎L3-4"),
    ]

    for i, (procedure_name, location) in enumerate(invasive_types * 2):
        idx = i + 6
        patient_id = patient_ids[idx % 10]
        patient_name = patient_names[idx % 10]
        form_time = base_time - timedelta(days=random.randint(0, 30))

        consent_items = [
            ConsentItem(
                item_type="有创操作",
                allowed_action=procedure_name,
                scope={
                    "location": location,
                    "purpose": random.choice(["诊断", "治疗", "引流"])
                },
                constraints={
                    "max_attempts": 2
                }
            ),
            ConsentItem(
                item_type="麻醉",
                allowed_action="局部麻醉",
                scope={"method": "利多卡因局部浸润"},
                constraints={}
            )
        ]

        forms.append(ConsentForm(
            form_id=f"CF-INVAS-{str(i+1).zfill(4)}",
            patient_id=patient_id,
            patient_name=patient_name,
            form_type="有创操作知情同意书",
            consent_items=consent_items,
            effective_time=form_time.isoformat(),
            expiry_time=(form_time + timedelta(days=3)).isoformat(),
            signatures=[
                {"type": "patient", "time": form_time.isoformat(), "status": "signed"},
                {"type": "doctor", "time": form_time.isoformat(), "status": "signed"}
            ],
            department=random.choice(["内科", "肿瘤科", "血液科"]),
            doctor_name=random.choice(["周医生", "吴医生", "郑医生"])
        ))

    return forms


def simulate_orders() -> List[MedicalOrder]:
    """
    生成患者模拟医嘱数据（覆盖同意书范围内外各类操作）
    """
    base_time = datetime.now()
    patient_ids = generate_patient_ids(10)
    patient_names = generate_patient_names(10)
    orders = []
    order_counter = 1

    # 为每个患者生成多类型医嘱，包含正常和违规场景
    for i, (patient_id, patient_name) in enumerate(zip(patient_ids, patient_names)):
        patient_base_time = base_time - timedelta(days=random.randint(0, 30))

        # 正常手术医嘱（在同意书范围内）
        orders.append(MedicalOrder(
            order_id=f"ORD-{str(order_counter).zfill(6)}",
            patient_id=patient_id,
            patient_name=patient_name,
            order_type="手术",
            action=f"腹腔镜胆囊切除术",
            start_time=(patient_base_time + timedelta(hours=2)).isoformat(),
            department="肝胆外科",
            ordered_by="张医生"
        ))
        order_counter += 1

        # 正常麻醉医嘱
        orders.append(MedicalOrder(
            order_id=f"ORD-{str(order_counter).zfill(6)}",
            patient_id=patient_id,
            patient_name=patient_name,
            order_type="麻醉",
            action="全身麻醉",
            start_time=(patient_base_time + timedelta(hours=1)).isoformat(),
            department="麻醉手术科",
            ordered_by="李医生"
        ))
        order_counter += 1

        # 违规场景1：超范围手术（患者未签署该部位手术同意书）
        orders.append(MedicalOrder(
            order_id=f"ORD-{str(order_counter).zfill(6)}",
            patient_id=patient_id,
            patient_name=patient_name,
            order_type="手术",
            action="胃癌根治术",  # 不在同意书范围内
            start_time=(patient_base_time + timedelta(days=1)).isoformat(),
            department="胃肠外科",
            ordered_by="王医生"
        ))
        order_counter += 1

        # 违规场景2：超剂量用药
        orders.append(MedicalOrder(
            order_id=f"ORD-{str(order_counter).zfill(6)}",
            patient_id=patient_id,
            patient_name=patient_name,
            order_type="用药",
            action="抗生素治疗",
            drug_name="头孢呋辛",
            dosage="6g",  # 超出常规剂量
            route="静脉滴注",
            start_time=(patient_base_time + timedelta(hours=4)).isoformat(),
            department="肝胆外科",
            ordered_by="张医生"
        ))
        order_counter += 1

        # 违规场景3：未授权的有创操作
        if i % 2 == 0:
            orders.append(MedicalOrder(
                order_id=f"ORD-{str(order_counter).zfill(6)}",
                patient_id=patient_id,
                patient_name=patient_name,
                order_type="有创操作",
                action="经皮肝穿刺活检",  # 未在同意书中授权
                start_time=(patient_base_time + timedelta(days=2)).isoformat(),
                department="消化内科",
                ordered_by="赵医生"
            ))
            order_counter += 1

        # 正常输血医嘱
        orders.append(MedicalOrder(
            order_id=f"ORD-{str(order_counter).zfill(6)}",
            patient_id=patient_id,
            patient_name=patient_name,
            order_type="输血",
            action="术中备血",
            drug_name="红细胞悬液",
            dosage="2单位",
            route="静脉",
            start_time=(patient_base_time + timedelta(hours=3)).isoformat(),
            department="肝胆外科",
            ordered_by="张医生"
        ))
        order_counter += 1

        # 违规场景4：过期操作（超出同意书有效期）
        orders.append(MedicalOrder(
            order_id=f"ORD-{str(order_counter).zfill(6)}",
            patient_id=patient_id,
            patient_name=patient_name,
            order_type="手术",
            action="阑尾切除术",
            start_time=(patient_base_time + timedelta(days=10)).isoformat(),  # 超出7天有效期
            department="胃肠外科",
            ordered_by="王医生"
        ))
        order_counter += 1

        # 正常检查医嘱（通常不需要特殊同意）
        orders.append(MedicalOrder(
            order_id=f"ORD-{str(order_counter).zfill(6)}",
            patient_id=patient_id,
            patient_name=patient_name,
            order_type="检查",
            action="腹部CT平扫",
            start_time=(patient_base_time + timedelta(hours=6)).isoformat(),
            department="放射科",
            ordered_by="张医生"
        ))
        order_counter += 1

    return orders


def load_from_json(file_path: str, data_type: str = "consent") -> Any:
    """
    从文件加载同意书或医嘱数据

    Args:
        file_path: JSON 文件路径
        data_type: "consent" 或 "order"

    Returns:
        解析后的数据列表

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 数据格式错误
    """
    import os

    # 文件存在性检查
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"数据文件不存在: {file_path}")

    # 文件大小检查（防止超大文件）
    file_size = os.path.getsize(file_path)
    if file_size > 100 * 1024 * 1024:  # 100MB
        raise ValueError(f"数据文件过大 ({file_size / (1024*1024):.1f}MB)，请使用更小的数据文件")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON 格式错误: {file_path}, 错误: {e}")
    except IOError as e:
        raise IOError(f"读取文件失败: {file_path}, 错误: {e}")

    # 数据格式检查
    if not isinstance(data, list):
        raise ValueError(f"数据格式错误: 期望列表格式, 实际: {type(data)}")

    if data_type == "consent":
        forms = []
        required_fields = ["form_id", "patient_id", "form_type", "effective_time"]
        for i, item in enumerate(data):
            if not isinstance(item, dict):
                raise ValueError(f"同意书第 {i+1} 项格式错误: 期望字典格式")
            # 检查必填字段
            missing_fields = [f for f in required_fields if f not in item]
            if missing_fields:
                raise ValueError(f"同意书第 {i+1} 项缺少必要字段: {missing_fields}")
            consent_items = [
                ConsentItem(**ci) for ci in item.get("consent_items", [])
                if isinstance(ci, dict)
            ]
            forms.append(ConsentForm(
                form_id=item["form_id"],
                patient_id=item["patient_id"],
                patient_name=item.get("patient_name", ""),
                form_type=item["form_type"],
                consent_items=consent_items,
                effective_time=item["effective_time"],
                expiry_time=item.get("expiry_time"),
                signatures=item.get("signatures", []),
                department=item.get("department", ""),
                doctor_name=item.get("doctor_name", "")
            ))
        return forms
    elif data_type == "order":
        orders = []
        required_fields = ["order_id", "patient_id", "order_type", "action", "start_time"]
        for i, item in enumerate(data):
            if not isinstance(item, dict):
                raise ValueError(f"医嘱第 {i+1} 项格式错误: 期望字典格式")
            # 检查必填字段
            missing_fields = [f for f in required_fields if f not in item]
            if missing_fields:
                raise ValueError(f"医嘱第 {i+1} 项缺少必要字段: {missing_fields}")
            orders.append(MedicalOrder(
                order_id=item["order_id"],
                patient_id=item["patient_id"],
                patient_name=item.get("patient_name", ""),
                order_type=item["order_type"],
                action=item["action"],
                drug_name=item.get("drug_name"),
                dosage=item.get("dosage"),
                route=item.get("route"),
                start_time=item["start_time"],
                department=item.get("department", ""),
                ordered_by=item.get("ordered_by", "")
            ))
        return orders
    else:
        raise ValueError(f"Unknown data_type: {data_type}")


def save_to_json(data: List, file_path: str) -> None:
    """
    将同意书或医嘱数据保存为 JSON 文件

    Args:
        data: 数据列表
        file_path: 输出文件路径
    """
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump([item.to_dict() if hasattr(item, 'to_dict') else item for item in data],
                  f, ensure_ascii=False, indent=2)


def get_consent_forms_sample() -> List[Dict[str, Any]]:
    """返回示例同意书数据（字典格式，方便测试）"""
    forms = simulate_consent_forms()
    return [form.to_dict() for form in forms]


def get_orders_sample() -> List[Dict[str, Any]]:
    """返回示例医嘱数据（字典格式，方便测试）"""
    orders = simulate_orders()
    return [order.to_dict() for order in orders]


if __name__ == "__main__":
    # 测试数据生成
    print("生成模拟同意书数据...")
    forms = simulate_consent_forms()
    print(f"共生成 {len(forms)} 份同意书")

    print("\n生成模拟医嘱数据...")
    orders = simulate_orders()
    print(f"共生成 {len(orders)} 条医嘱")

    # 保存示例数据
    print("\n保存示例数据到 data/ 目录...")
    save_to_json(forms, "data/sample_consent_forms.json")
    save_to_json(orders, "data/sample_orders.json")
    print("完成！")
