from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

class ConflictType(Enum):
    NOT_FOUND = "not_found"
    AMBIGUOUS = "ambiguous"
    INVALID_FORMAT = "invalid_format"

@dataclass
class Conflict:
    line_index: int
    field: str
    original_value: str
    conflict_type: ConflictType
    candidates: List[Dict] = field(default_factory=list)
    message: str = ""

@dataclass
class AccreditationItem:
    """Одна строка таблицы (до маппинга)"""
    object_name: str
    object_code: Optional[str] = None
    okpd2_code: Optional[str] = None
    tnved_code: Optional[str] = None
    norm_document: Optional[str] = None
    validation_scheme: Optional[str] = None
    tech_methods: Optional[str] = None

@dataclass
class MappedItem:
    """Одна строка после маппинга"""
    object_id: Optional[int] = None
    okpd2_id: Optional[int] = None
    tnved_id: Optional[int] = None
    norm_doc_id: Optional[int] = None
    scheme_id: Optional[int] = None
    has_conflicts: bool = False
    conflicts: List[Conflict] = field(default_factory=list)

@dataclass
class AccreditationDocument:
    """Полный документ"""
    entity_name: str
    signatory_position: str
    signatory_fio: str
    accreditation_type: str = "Аккредитация"
    entity_type: str = "Орган по сертификации продукции"
    items: List[AccreditationItem] = field(default_factory=list)
    mapped_items: List[MappedItem] = field(default_factory=list)