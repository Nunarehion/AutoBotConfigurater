import argparse
import json
import sys
from pathlib import Path
from datetime import datetime

from parser import JSONParser
from mapper import DictionaryMapper
from api_client import FSAApiClient
from generator import DocumentGenerator
from config import OUTPUT_DIR

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', '-i', required=True)
    parser.add_argument('--output', '-o', default=str(OUTPUT_DIR))
    parser.add_argument('--dry-run', action='store_true')
    
    args = parser.parse_args()
    
    api_client = FSAApiClient(headless=False)  # headless=False чтобы видеть браузер
    
    print(f"Чтение: {args.input}")
    doc = JSONParser.parse_file(args.input)
    print(f"Строк: {len(doc.items)}")
    
    print("Загрузка справочников и маппинг...")
    mapper = DictionaryMapper(api_client)
    
    for idx, item in enumerate(doc.items):
        mapped = mapper.map_item(item, idx)
        doc.mapped_items.append(mapped)
        if mapped.has_conflicts:
            for c in mapped.conflicts:
                print(f"Конфликт строка {idx+1}: {c.field} = {c.original_value} -> {c.message}")
    
    if args.dry_run:
        print("Dry-run завершён")
    else:
        print("Генерация PDF...")
        gen = DocumentGenerator()
        pdf = api_client.export_pdf(gen.generate_json(doc))
        out = Path(args.output) / f"doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        out.write_bytes(pdf)
        print(f"Сохранён: {out}")
    
    api_client.close()

if __name__ == "__main__":
    main()