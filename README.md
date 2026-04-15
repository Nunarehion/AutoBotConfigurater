# RossAutoBotConfigurater

Автоматическая генерация PDF области аккредитации через API Росаккредитации.

## Установка

```bash
# Установить зависимости
pip install playwright
playwright install chromium


# Сухой запуск (только маппинг, без отправки)
python3 app/cli.py --input app/example_input.json --dry-run

# Реальный запуск (генерация PDF)
python3 app/cli.py --input app/example_input.json --output ./output/
```
