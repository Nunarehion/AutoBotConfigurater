import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
CACHE_DIR = BASE_DIR / "cache"
OUTPUT_DIR = BASE_DIR / "output"

CACHE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

API_BASE_URL = "https://config.fsa.gov.ru"
API_ENDPOINTS = {
    "export_pdf": "/api/accreditation/declaration/export/pdf",
    "cert_product_list_ru": "/api/dictionary/cert_product_list_ru/elements",
    "okpd2_product": "/api/dictionary/okpd2_product/elements",
    "tnved": "/api/dictionary/tnved/elements",
    "norm_doc_gost_requirements": "/api/dictionary/norm_doc_gost_requirements/elements",
    "norm_doc_gost_methods": "/api/dictionary/norm_doc_gost_methods/elements",
    "ep_rf_scheme": "/api/dictionary/ep_rf_scheme/elements",
    "business_line_type": "/api/dictionary/business_line_type/elements",
}

REQUEST_DELAY = 0.5
CACHE_TTL = 86400