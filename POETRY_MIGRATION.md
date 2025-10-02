# Миграция на Poetry

Этот документ описывает процесс перехода проекта на Poetry для управления зависимостями.

## Установка Poetry

### macOS / Linux
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

### Windows (PowerShell)
```powershell
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | py -
```

### Проверка установки
```bash
poetry --version
```

## Настройка проекта

### 1. Инициализация Poetry (уже сделано)

Файл `pyproject.toml` уже создан и содержит все необходимые зависимости.

### 2. Установка зависимостей

```bash
# Установить все зависимости из pyproject.toml
poetry install

# Установить только production зависимости (без dev)
poetry install --only main

# Обновить зависимости
poetry update
```

### 3. Активация виртуального окружения

```bash
# Активировать shell с виртуальным окружением
poetry shell

# Или запустить команду в окружении Poetry
poetry run python src/main.py
```

### 4. Запуск приложения

```bash
# Через Poetry
poetry run teamcity-reporter

# Или через прямой запуск
poetry run python src/main.py

# В активированном окружении
poetry shell
python src/main.py
```

## Управление зависимостями

### Добавление новых зависимостей

```bash
# Production зависимость
poetry add requests

# Development зависимость
poetry add --group dev pytest

# С указанием версии
poetry add "requests>=2.31.0"
```

### Удаление зависимостей

```bash
poetry remove requests
```

### Просмотр зависимостей

```bash
# Список всех зависимостей
poetry show

# Дерево зависимостей
poetry show --tree

# Устаревшие пакеты
poetry show --outdated
```

## Работа с виртуальными окружениями

### Где находится окружение

```bash
# Показать путь к окружению
poetry env info --path

# Показать информацию об окружении
poetry env info
```

### Управление окружениями

```bash
# Список окружений
poetry env list

# Удалить окружение
poetry env remove python3.10

# Использовать конкретную версию Python
poetry env use python3.11
```

## Экспорт requirements.txt

Если вам нужен `requirements.txt` для совместимости:

```bash
# Экспорт production зависимостей
poetry export -f requirements.txt --output requirements.txt --without-hashes

# С dev зависимостями
poetry export -f requirements.txt --output requirements-dev.txt --with dev --without-hashes
```

## Скрипты

В `pyproject.toml` определен скрипт:

```bash
poetry run teamcity-reporter
```

Это эквивалентно:
```bash
poetry run python src/main.py
```

## Обновление проекта

### Обновить все зависимости

```bash
poetry update
```

### Обновить конкретный пакет

```bash
poetry update requests
```

### Обновить Poetry

```bash
poetry self update
```

## CI/CD интеграция

### GitHub Actions

```yaml
- name: Install Poetry
  uses: snok/install-poetry@v1
  with:
    version: latest
    
- name: Install dependencies
  run: poetry install

- name: Run tests
  run: poetry run pytest
```

### GitLab CI

```yaml
test:
  image: python:3.10
  before_script:
    - pip install poetry
    - poetry install
  script:
    - poetry run pytest
```

### TeamCity

Build Step:
```bash
pip install poetry
poetry install
poetry run python src/main.py
```

## Docker с Poetry

Обновленный Dockerfile:

```dockerfile
FROM python:3.10-slim

# Install Poetry
RUN pip install poetry

# Copy project files
WORKDIR /app
COPY pyproject.toml poetry.lock ./

# Install dependencies
RUN poetry config virtualenvs.create false \
    && poetry install --only main --no-interaction --no-ansi

# Copy application
COPY src/ ./src/
COPY config/ ./config/

ENV PYTHONUNBUFFERED=1

CMD ["poetry", "run", "teamcity-reporter"]
```

## Преимущества Poetry

✅ **Управление зависимостями**: Автоматическое разрешение конфликтов
✅ **Lock файл**: Воспроизводимые установки через poetry.lock
✅ **Изоляция**: Встроенное управление виртуальными окружениями
✅ **Простота**: Единый файл конфигурации (pyproject.toml)
✅ **Скрипты**: Удобное определение точек входа
✅ **Dev зависимости**: Разделение production и development пакетов

## Миграция с pip/requirements.txt

Если у вас уже есть `requirements.txt`:

```bash
# Добавить зависимости из requirements.txt
cat requirements.txt | xargs poetry add

# Или для dev зависимостей
cat requirements-dev.txt | xargs poetry add --group dev
```

## Частые проблемы

### Poetry не находит Python

```bash
# Указать путь к Python явно
poetry env use /usr/bin/python3.10
```

### Конфликты зависимостей

```bash
# Очистить кеш
poetry cache clear pypi --all

# Переустановить зависимости
poetry install --no-cache
```

### Медленная установка

```bash
# Использовать параллельную установку
poetry install --no-cache -vvv
```

## Полезные команды

```bash
# Проверить конфигурацию
poetry check

# Показать конфигурацию
poetry config --list

# Билд проекта
poetry build

# Публикация (если нужно)
poetry publish
```

## Конфигурация Poetry

Отключить создание виртуального окружения в текущем проекте:
```bash
poetry config virtualenvs.in-project true
```

Это создаст `.venv` в корне проекта.

## Дополнительно

- Документация Poetry: https://python-poetry.org/docs/
- Основные команды: https://python-poetry.org/docs/cli/
- Управление зависимостями: https://python-poetry.org/docs/dependency-specification/
