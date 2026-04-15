# app/api_client.py
import time
import json
import re
from typing import Dict, Any, Optional
from playwright.sync_api import sync_playwright
from config import API_BASE_URL, API_ENDPOINTS
from cache import DictionaryCache

class FSAApiClient:
    def __init__(self, headless: bool = True, storage_state: str = "auth.json"):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=headless)
        
        # Загружаем сохранённое состояние
        self.context = self.browser.new_context(storage_state=storage_state)
        self.page = self.context.new_page()
        self.cache = DictionaryCache()
        
        print("  → Браузер запущен с сохранённой сессией")
        
        # Заходим на главную страницу
        self.page.goto("https://config.fsa.gov.ru/", wait_until="networkidle")
        time.sleep(3)
        
        # Пробуем получить токен разными способами
        self.ajax_token = None
        
        # Способ 1: из meta-тега
        self.ajax_token = self.page.evaluate("""
            () => {
                const meta = document.querySelector('meta[name="ajax-token"]');
                return meta ? meta.getAttribute('content') : null;
            }
        """)
        
        # Способ 2: из скрипта
        if not self.ajax_token:
            self.ajax_token = self.page.evaluate("""
                () => {
                    const scripts = document.querySelectorAll('script');
                    for (let script of scripts) {
                        const match = script.textContent.match(/ajax-token["']?:\\s*["']([^"']+)["']/);
                        if (match) return match[1];
                    }
                    return null;
                }
            """)
        
        # Способ 3: сделать запрос на /login для получения токена
        if not self.ajax_token:
            print("  → Пытаемся получить токен через /login...")
            try:
                response = self.page.request.post(
                    "https://config.fsa.gov.ru/login",
                    headers={"Content-Type": "application/json"},
                    data=json.dumps({"username": "anonymous", "password": "hrgesf7HDR67Bd"})
                )
                if 'x-ajax-token' in response.headers:
                    self.ajax_token = response.headers['x-ajax-token']
                elif response.status == 200:
                    body = response.json()
                    self.ajax_token = body.get('token') or body.get('x-ajax-token')
            except Exception as e:
                print(f"  → Ошибка при получении токена: {e}")
        
        if self.ajax_token:
            print(f"  → Получен x-ajax-token: {self.ajax_token[:50]}...")
        else:
            print("  → Не удалось получить x-ajax-token, пробуем без него")
        
        print("  → Браузер готов.")

    def _make_request(self, method: str, endpoint: str, data: Dict = None) -> Any:
        """Выполнение запросов через браузер."""
        url = f"{API_BASE_URL}{endpoint}"
        print(f"  → Запрос ({method}): {endpoint}")

        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }
        
        if self.ajax_token:
            headers['x-ajax-token'] = self.ajax_token
            headers['x-requested-with'] = 'XMLHttpRequest'

        try:
            if method.upper() == "GET":
                response = self.page.request.get(url, headers=headers, timeout=60000)
            else:
                response = self.page.request.post(url, headers=headers, data=json.dumps(data) if data else None, timeout=60000)
            
            print(f"  ← Статус: {response.status}")
            
            if response.status != 200:
                raise Exception(f"HTTP {response.status}: {response.text()[:200]}")
            
            try:
                return response.json()
            except:
                return response.body()
                
        except Exception as e:
            raise Exception(f"Ошибка: {str(e)}")

    def get_dictionary(self, dict_name: str, parent_id: Optional[int] = None) -> Dict:
        """Получить элементы справочника."""
        endpoint = API_ENDPOINTS.get(dict_name)
        if not endpoint:
            raise ValueError(f"Unknown dictionary: {dict_name}")

        params = {}
        full_endpoint = endpoint
        if parent_id is not None:
            full_endpoint += f"?parentId={parent_id}"
            params['parentId'] = parent_id

        cached = self.cache.get(dict_name, params)
        if cached:
            print(f"  → Из кеша: {dict_name}")
            return cached

        data = self._make_request("GET", full_endpoint)
        self.cache.set(dict_name, data, params)
        return data

    def export_pdf(self, document_json: Dict) -> bytes:
        """Экспорт PDF."""
        print("  → Отправка запроса на генерацию PDF...")
        result = self._make_request("POST", API_ENDPOINTS['export_pdf'], data=document_json)
        if isinstance(result, list):
            return bytes(result)
        return result

    def close(self):
        """Закрыть браузер."""
        print("  → Закрываем браузер...")
        self.browser.close()
        self.playwright.stop()