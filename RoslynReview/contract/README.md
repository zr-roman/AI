# Контракт MCP-сервера

`tools.json` — снимок того, что .NET-сервер `RoslynReview.McpServer` сообщает клиентам в `tools/list`: имена
инструментов, `inputSchema` и `outputSchema`. Это единственное место, где форма данных описана для обоих проектов.

```
dotnet/ (C# records)                      источник правды
        │  тест Tool_schemas_match_the_committed_contract
        ▼
contract/tools.json                       снимок, лежит в git
        │  python-api/tools/generate_models.py
        ▼
python-api/src/roslyn_review_api/_generated.py     Pydantic-модели, руками не правятся
```

## Как менять контракт

1. Поменяйте C#-запись или сигнатуру инструмента в `RoslynReview`.
2. Обновите снимок. `dotnet test` без переменной сравнивает сервер со снимком и падает, если они разошлись:

   ```powershell
   $env:UPDATE_CONTRACT = "1"; dotnet test; Remove-Item Env:UPDATE_CONTRACT
   ```
   ```bash
   UPDATE_CONTRACT=1 dotnet test
   ```

3. Перегенерируйте модели в `python-api`:

   ```bash
   uv run python tools/generate_models.py
   ```

4. Закоммитьте `tools.json` и `_generated.py` вместе с изменением в C#. Если в схеме появился новый вложенный объект,
   генератор остановится и попросит задать ему имя в `CLASS_NAMES` (`tools/generate_models.py`).

## Что проверяется автоматически

| Проверка | Где | Что ловит |
|----------|-----|-----------|
| Сервер совпадает со снимком | `RoslynReview.Tests`, `McpServerTests` | Изменили C# и забыли обновить снимок |
| `_generated.py` совпадает со снимком | `python-api/tests/test_contract.py` | Обновили снимок и забыли перегенерировать модели |
| Аргументы вызовов совпадают с `inputSchema` | там же | Опечатка в `symbolId`, пропущенный обязательный аргумент |

Не покрыто: тексты ошибок инструментов (`symbol_not_found` в `server.py` ищет подстроку в сообщении) и лимиты
(`maxLines` 10–2000, `maxResults` 1–500), они пока описаны отдельно в C# и в `Field(ge=, le=)`.
