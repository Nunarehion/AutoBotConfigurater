from typing import List, Dict, Any
from models import AccreditationDocument, MappedItem
from config import API_BASE_URL

class DocumentGenerator:
    def __init__(self):
        pass
    
    def _build_accreditation_items(self, mapped_items: List[MappedItem]) -> List[Dict]:
        """Собрать accreditationItems из мапленных строк"""
        items_list = []
        
        for idx, item in enumerate(mapped_items, start=1):
            if item.has_conflicts:
                continue
            
            # Пропускаем строки без ID объекта
            if not item.object_id:
                continue
            
            row_items = []
            
            # Объект сертификации
            row_items.append({
                "name": "objectName",
                "type": "base",
                "value": {
                    "type": "dictionary",
                    "value": {"id": item.object_id}
                }
            })
            
            # ОКПД2
            if item.okpd2_id:
                row_items.append({
                    "name": "okpd2Code",
                    "type": "base",
                    "value": {
                        "type": "code",
                        "value": {"id": item.okpd2_id}
                    }
                })
            
            # ТН ВЭД
            if item.tnved_id:
                row_items.append({
                    "name": "tnvedCode",
                    "type": "base",
                    "value": {
                        "type": "code",
                        "value": {"id": item.tnved_id}
                    }
                })
            
            # Нормативный документ
            if item.norm_doc_id:
                row_items.append({
                    "name": "normDocument",
                    "type": "normativeDocument",
                    "value": {
                        "type": "normativeDocument",
                        "value": {"id": item.norm_doc_id}
                    }
                })
            
            # Схема сертификации
            if item.scheme_id:
                row_items.append({
                    "name": "validationScheme",
                    "type": "base",
                    "value": {
                        "type": "dictionary",
                        "value": {"id": item.scheme_id}
                    }
                })
            
            items_list.append({
                "indexNumber": idx,
                "items": row_items
            })
        
        return items_list
    
    def generate_json(self, doc: AccreditationDocument) -> Dict[str, Any]:
        """Сформировать JSON для отправки в API"""
        
        accreditation_items = self._build_accreditation_items(doc.mapped_items)
        
        document = {
            "version": 1,
            "isDraft": False,
            "accreditedEntityName": doc.entity_name,
            "signatoryPosition": doc.signatory_position,
            "signatoryFio": doc.signatory_fio,
            "declarationInfo": {
                "accreditationType": {"id": 1, "name": doc.accreditation_type},
                "accreditedEntityType": {"id": 68, "name": doc.entity_type}
            },
            "accreditationLines": [
                {
                    "address": {
                        "postalCode": "123456",
                        "region": {"id": 77, "name": "Москва"},
                        "city": "Москва",
                        "street": "Улица",
                        "house": "1"
                    },
                    "accreditationAreas": [
                        {
                            "businessLineType": {"id": 80},
                            "accreditationItems": accreditation_items
                        }
                    ]
                }
            ]
        }
        
        return document