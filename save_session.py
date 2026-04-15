from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    
    print("Открываем сайт...")
    page.goto("https://config.fsa.gov.ru/")
    
    print("\n👉 ВОЙДИ В АККАУНТ ВРУЧНУЮ")
    print("👉 Нажми Enter после того, как войдёшь и увидишь интерфейс")
    input()
    
    # Сохраняем состояние
    context.storage_state(path="auth.json")
    print("✅ Сессия сохранена в auth.json")
    
    browser.close()
