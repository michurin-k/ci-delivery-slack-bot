# Quick Start Guide

## Установка и первый запуск

### 1. Установка Poetry (один раз)

```bash
curl -sSL https://install.python-poetry.org | python3 -
```

### 2. Установка проекта

```bash
# Клонировать репозиторий
git clone <repo-url>
cd teamcity-slack-reporter

# Установить зависимости
poetry install
```

### 3. Настройка

```bash
# Скопировать пример конфигурации
cp .env.example .env

# Отредактировать .env
nano .env  # или vim, или любой другой редактор
```

Заполните:
```env
TEAMCITY_URL=https://teamcity.your-company.com
TEAMCITY_TOKEN=your_token
SLACK_BOT_TOKEN=xoxb-your-token
ASANA_TOKEN=your_asana_token  # опционально
```

### 4. Запуск

```bash
# Вариант 1: Через скрипт
poetry run teamcity-reporter

# Вариант 2: Прямой запуск
poetry run python src/main.py

# Вариант 3: В активированном окружении
poetry shell
python src/main.py
```

## Частые команды

### Работа с зависимостями

```bash
# Добавить новую зависимость
poetry add package-name

# Добавить dev зависимость
poetry add --group dev pytest

# Обновить все зависимости
poetry update

# Показать список зависимостей
poetry show
```

### Запуск и тестирование

```bash
# Запуск приложения
poetry run teamcity-reporter

# Тестирование компонентов
poetry run python test_components.py

# Запуск тестов (когда будут добавлены)
poetry run pytest

# Форматирование кода
poetry run black src/

# Линтинг
poetry run flake8 src/
```

### Работа с окружением

```bash
# Войти в shell с активированным окружением
poetry shell

# Показать путь к окружению
poetry env info

# Выйти из окружения
exit
```

### Экспорт requirements.txt (если нужно)

```bash
# Для production
poetry export -f requirements.txt --output requirements.txt --without-hashes

# С dev зависимостями
poetry export -f requirements.txt --output requirements-dev.txt --with dev --without-hashes
```

## Разработка

### Добавление новой функциональности

1. Создайте новую ветку:
```bash
git checkout -b feature/your-feature
```

2. Внесите изменения в код

3. Убедитесь что код форматирован:
```bash
poetry run black src/
poetry run flake8 src/
```

4. Протестируйте:
```bash
poetry run python test_components.py
```

5. Закоммитьте и создайте PR:
```bash
git add .
git commit -m "Add: your feature description"
git push origin feature/your-feature
```

## Структура проекта

```
teamcity-slack-reporter/
├── src/                    # Исходный код
│   ├── main.py            # Точка входа
│   ├── teamcity_client.py # TeamCity API
│   ├── slack_reporter.py  # Slack интеграция
│   └── asana_client.py    # Asana API
├── config/                # Конфигурация
│   └── config.yaml        # YAML конфиг
├── tests/                 # Тесты (будут добавлены)
├── pyproject.toml         # Poetry конфигурация
├── requirements.txt       # pip зависимости (legacy)
├── .env                   # Переменные окружения (не в git)
└── README.md             # Документация
```

## Troubleshooting

### Poetry не находится после установки

Добавьте в PATH:
```bash
export PATH="$HOME/.local/bin:$PATH"
```

### Конфликты зависимостей

```bash
# Очистить кеш и переустановить
poetry cache clear pypi --all
poetry install
```

### Проблемы с Python версией

```bash
# Использовать конкретную версию
poetry env use python3.10
poetry install
```

## Полезные ссылки

- [Poetry Documentation](https://python-poetry.org/docs/)
- [Подробная миграция на Poetry](POETRY_MIGRATION.md)
- [Полная документация проекта](README.md)
