# parser.py
import json
from typing import List, Dict, Any
from models import AccreditationDocument, AccreditationItem

class JSONParser:
    """Временный парсер для JSON (до получения XML)"""
    
    @staticmethod
    def parse(json_data: Dict[str, Any]) -> AccreditationDocument:
        """Парсит JSON во внутреннюю модель"""
        
        doc = AccreditationDocument(
            entity_name=json_data.get('entity_name', 'Тестовая организация'),
            signatory_position=json_data.get('signatory_position', 'Генеральный директор'),
            signatory_fio=json_data.get('signatory_fio', 'Иванов И.И.'),
            accreditation_type=json_data.get('accreditation_type', 'Аккредитация'),
            entity_type=json_data.get('entity_type', 'Орган по сертификации продукции')
        )
        
        # Парсим строки
        items_data = json_data.get('items', [])
        for item_data in items_data:
            acc_item = AccreditationItem(
                object_name=item_data.get('object_name', ''),
                object_code=item_data.get('object_code'),
                okpd2_code=item_data.get('okpd2_code'),
                tnved_code=item_data.get('tnved_code'),
                norm_document=item_data.get('norm_document'),
                validation_scheme=item_data.get('validation_scheme'),
                tech_methods=item_data.get('tech_methods')
            )
            doc.items.append(acc_item)
        
        return doc
    
    @staticmethod
    def parse_file(filepath: str) -> AccreditationDocument:
        """Парсит JSON файл"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return JSONParser.parse(data)