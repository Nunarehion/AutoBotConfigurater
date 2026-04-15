# app/mapper.py
import re
import time
from typing import Optional, List, Dict, Tuple
from models import AccreditationItem, MappedItem, Conflict, ConflictType
from api_client import FSAApiClient

class DictionaryMapper:
    def __init__(self, api_client: FSAApiClient):
        self.api = api_client
        self._loaded = False
        
        # Словари для хранения справочников
        self.cert_objects = {}      # id -> {id, name, code, parentId}
        self.cert_objects_by_name = {}  # name_lower -> object
        self.okpd2_by_code = {}     # code -> {id, code, name}
        self.tnved_by_code = {}     # code -> {id, code, name}
        self.norm_docs_by_code = {} # code -> {id, code, name}
        self.schemes_by_code = {}   # code -> {id, code, name}
        
        # Загружаем всё при создании
        self._load_all_dictionaries()
    
    def _load_all_dictionaries(self):
        """Загрузить ВСЕ справочники при инициализации"""
        print("\n📥 Загрузка справочников Росаккредитации...")
        start_time = time.time()
        
        # 1. Схемы сертификации (маленький)
        print("  ├─ Загрузка схем сертификации...", end=" ", flush=True)
        self._load_validation_schemes()
        print(f"✓ {len(self.schemes_by_code)} записей")
        
        # 2. ГОСТы требования
        print("  ├─ Загрузка нормативных документов (требования)...", end=" ", flush=True)
        self._load_norm_docs('norm_doc_gost_requirements')
        print(f"✓ {len(self.norm_docs_by_code)} записей")
        
        # 3. ГОСТы методы
        print("  ├─ Загрузка нормативных документов (методы)...", end=" ", flush=True)
        self._load_norm_docs('norm_doc_gost_methods')
        print(f"✓ {len(self.norm_docs_by_code)} записей (всего)")
        
        # 4. Объекты сертификации (дерево)
        print("  ├─ Загрузка объектов сертификации...", end=" ", flush=True)
        self._load_cert_objects_tree()
        print(f"✓ {len(self.cert_objects)} узлов")
        
        # 5. ОКПД2 (пропускаем - слишком большой)
        print("  ├─ Загрузка ОКПД2...", end=" ", flush=True)
        self._load_okpd2()
        print(f"✓ {len(self.okpd2_by_code)} записей (поиск через API)")
        
        # 6. ТН ВЭД
        print("  ├─ Загрузка ТН ВЭД...", end=" ", flush=True)
        self._load_tnved()
        print(f"✓ {len(self.tnved_by_code)} записей")
        
        elapsed = time.time() - start_time
        print(f"\n✅ Все справочники загружены за {elapsed:.1f} секунд\n")
        self._loaded = True
    
    def _load_validation_schemes(self):
        """Загрузка схем сертификации"""
        try:
            data = self.api.get_dictionary('ep_rf_scheme')
            if 'root' in data:
                for item in data['root']:
                    code = item.get('code', '')
                    if code:
                        self.schemes_by_code[code] = item
                        name = item.get('name', '')
                        if name:
                            self.schemes_by_code[name] = item
        except Exception as e:
            print(f"\n⚠️ Ошибка загрузки схем: {e}")
    
    def _load_norm_docs(self, dict_name: str):
        """Загрузка нормативных документов (ГОСТы)"""
        try:
            data = self.api.get_dictionary(dict_name)
            if 'root' in data:
                for item in data['root']:
                    code = item.get('code', '')
                    if code:
                        normalized = self.normalize_gost(code)
                        self.norm_docs_by_code[normalized] = item
                        self.norm_docs_by_code[code] = item
        except Exception as e:
            print(f"\n⚠️ Ошибка загрузки {dict_name}: {e}")
    
    def _load_cert_objects_tree(self):
        """Загрузка дерева объектов сертификации (только корни)"""
        try:
            data = self.api.get_dictionary('cert_product_list_ru', parent_id=1)
            self._load_tree_recursive(data)
        except Exception as e:
            print(f"\n⚠️ Ошибка загрузки дерева объектов: {e}")
    
    def _load_tree_recursive(self, nodes: dict):
        """Рекурсивно обойти и загрузить все узлы дерева"""
        if 'root' not in nodes:
            return
        
        for node in nodes['root']:
            node_id = node.get('id')
            if node_id:
                self.cert_objects[node_id] = node
                
                name = node.get('name', '')
                if name:
                    self.cert_objects_by_name[name.lower()] = node
                
                # Если есть дочерние элементы - загружаем их с паузой
                if node.get('anyChildren', False):
                    time.sleep(0.3)  # Пауза между запросами
                    try:
                        children = self.api.get_dictionary('cert_product_list_ru', parent_id=node_id)
                        self._load_tree_recursive(children)
                    except Exception as e:
                        print(f"\n⚠️ Ошибка загрузки детей для {node_id}: {e}")
    
    def _load_okpd2(self):
        """Загрузка справочника ОКПД2 отключена (слишком большой)"""
        self.okpd2_by_code = {}
    
    def _load_tnved(self):
        """Загрузка справочника ТН ВЭД"""
        try:
            data = self.api.get_dictionary('tnved')
            if 'root' in data:
                for item in data['root']:
                    code = item.get('code', '')
                    if code:
                        self.tnved_by_code[code] = item
        except Exception as e:
            print(f"\n⚠️ Ошибка загрузки ТН ВЭД: {e}")
    
    def normalize_gost(self, text: str) -> str:
        """Нормализация номера ГОСТа"""
        if not text:
            return ""
        
        text = text.upper().strip()
        
        # Удаляем префиксы
        prefixes = ['ГОСТ ', 'ГОСТ Р ', 'ГОСТ Р ИСО/МЭК ', 'ГОСТ ИСО/МЭК ']
        for prefix in prefixes:
            if text.startswith(prefix):
                text = text[len(prefix):]
                break
        
        # Извлекаем основной номер
        match = re.search(r'(\d+[-–]\d{4})', text)
        if match:
            return match.group(1)
        
        return text
    
    def normalize_okpd2(self, code: str) -> str:
        """Нормализация кода ОКПД2"""
        if not code:
            return ""
        return re.sub(r'[\.\s]', '', code.strip())
    
    def find_cert_object(self, name: str, code: str = None) -> Tuple[Optional[int], Optional[str]]:
        """Поиск объекта сертификации по названию или коду"""
        if not name and not code:
            return None, "Не указано ни название, ни код"
        
        # Сначала ищем по коду
        if code:
            for obj_id, obj in self.cert_objects.items():
                if obj.get('code') == code:
                    return obj_id, None
        
        # Потом по точному названию
        if name:
            name_lower = name.lower()
            if name_lower in self.cert_objects_by_name:
                return self.cert_objects_by_name[name_lower]['id'], None
            
            # Частичное совпадение
            for obj_name, obj in self.cert_objects_by_name.items():
                if name_lower in obj_name or obj_name in name_lower:
                    return obj['id'], f"Частичное совпадение: {obj['name']}"
        
        return None, f"Объект '{name}' не найден"
    
    def find_okpd2(self, code: str) -> Tuple[Optional[int], Optional[str]]:
        """Поиск ОКПД2 по коду (только в загруженном, если есть)"""
        if not code:
            return None, None
        
        normalized = self.normalize_okpd2(code)
        
        if normalized in self.okpd2_by_code:
            return self.okpd2_by_code[normalized]['id'], None
        
        # TODO: реализовать поиск через API
        return None, f"Код ОКПД2 '{code}' не найден"
    
    def find_tnved(self, code: str) -> Tuple[Optional[int], Optional[str]]:
        """Поиск ТН ВЭД по коду"""
        if not code:
            return None, None
        
        code = code.strip()
        
        if code in self.tnved_by_code:
            return self.tnved_by_code[code]['id'], None
        
        # Поиск частичного совпадения
        for tnved_code, item in self.tnved_by_code.items():
            if code in tnved_code or tnved_code.startswith(code):
                return item['id'], f"Частичное совпадение: {tnved_code}"
        
        return None, f"Код ТН ВЭД '{code}' не найден"
    
    def find_norm_doc(self, doc_text: str) -> Tuple[Optional[int], Optional[str]]:
        """Поиск нормативного документа по номеру"""
        if not doc_text:
            return None, None
        
        normalized = self.normalize_gost(doc_text)
        
        if normalized in self.norm_docs_by_code:
            return self.norm_docs_by_code[normalized]['id'], None
        
        # Поиск частичного совпадения
        for norm_code, item in self.norm_docs_by_code.items():
            if normalized in norm_code or norm_code in normalized:
                return item['id'], f"Частичное совпадение: {norm_code}"
        
        return None, f"Документ '{doc_text}' не найден"
    
    def find_validation_scheme(self, scheme_text: str) -> Tuple[Optional[int], Optional[str]]:
        """Поиск схемы сертификации"""
        if not scheme_text:
            return None, None
        
        scheme_text = scheme_text.strip().lower()
        
        if scheme_text in self.schemes_by_code:
            return self.schemes_by_code[scheme_text]['id'], None
        
        for code, scheme in self.schemes_by_code.items():
            if scheme_text in code.lower() or scheme_text in scheme.get('name', '').lower():
                return scheme['id'], f"Найдена схема: {code}"
        
        return None, f"Схема '{scheme_text}' не найдена"
    
    def map_item(self, item: AccreditationItem, index: int) -> MappedItem:
        """Маппинг одной строки"""
        mapped = MappedItem()
        
        # 1. Объект сертификации
        obj_id, warning = self.find_cert_object(item.object_name, item.object_code)
        mapped.object_id = obj_id
        if warning:
            mapped.conflicts.append(Conflict(
                line_index=index,
                field="object_name",
                original_value=item.object_name,
                conflict_type=ConflictType.NOT_FOUND,
                message=warning
            ))
        
        # 2. ОКПД2
        if item.okpd2_code:
            okpd2_id, warning = self.find_okpd2(item.okpd2_code)
            mapped.okpd2_id = okpd2_id
            if warning:
                mapped.conflicts.append(Conflict(
                    line_index=index,
                    field="okpd2_code",
                    original_value=item.okpd2_code,
                    conflict_type=ConflictType.NOT_FOUND,
                    message=warning
                ))
        
        # 3. ТН ВЭД
        if item.tnved_code:
            tnved_id, warning = self.find_tnved(item.tnved_code)
            mapped.tnved_id = tnved_id
            if warning:
                mapped.conflicts.append(Conflict(
                    line_index=index,
                    field="tnved_code",
                    original_value=item.tnved_code,
                    conflict_type=ConflictType.NOT_FOUND,
                    message=warning
                ))
        
        # 4. Нормативный документ
        if item.norm_document:
            norm_id, warning = self.find_norm_doc(item.norm_document)
            mapped.norm_doc_id = norm_id
            if warning:
                mapped.conflicts.append(Conflict(
                    line_index=index,
                    field="norm_document",
                    original_value=item.norm_document,
                    conflict_type=ConflictType.NOT_FOUND,
                    message=warning
                ))
        
        # 5. Схема сертификации
        if item.validation_scheme:
            scheme_id, warning = self.find_validation_scheme(item.validation_scheme)
            mapped.scheme_id = scheme_id
            if warning:
                mapped.conflicts.append(Conflict(
                    line_index=index,
                    field="validation_scheme",
                    original_value=item.validation_scheme,
                    conflict_type=ConflictType.NOT_FOUND,
                    message=warning
                ))
        
        mapped.has_conflicts = len(mapped.conflicts) > 0
        return mapped