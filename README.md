# TeamCity Slack Reporter with Asana Integration 📊

Автоматизированная система мониторинга статусов сборок TeamCity и задач Asana с отправкой отчетов в Slack.

## 🚀 Возможности

### TeamCity Integration
- ✅ Получение статусов сборок из TeamCity REST API
- 🔍 Фильтрация по веткам
- 📊 Группировка сборок по категориям
- ⏰ Отслеживание времени последней успешной сборки

### Asana Integration (NEW!)
- 📋 Получение задач из проекта Asana
- 🚨 Выявление "stale" задач (>1 день без исполнителя)
- 🔴 Отслеживание просроченных задач
- 📊 Группировка по Tech Project (custom field)
- 🗂️ Маппинг секций Asana на билды TeamCity
- 👥 Статистика по исполнителям

### Slack Reporting
- 💬 Rich-форматирование сообщений (Block Kit)
- 📢 Отправка в несколько каналов
- 🔗 Прямые ссылки на билды и задачи
- 📈 Визуальные индикаторы статусов

## 📋 Требования

- Python 3.10+
- TeamCity с включенным REST API
- Slack Bot с правами на отправку сообщений
- Asana Personal Access Token (для интеграции с Asana)

## 🛠️ Установка

### Требования

- Python 3.10+
- Poetry (рекомендуется) или pip
- TeamCity с включенным REST API
- Slack Bot с правами на отправку сообщений
- Asana Personal Access Token (опционально)

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd teamcity-slack-reporter
```

### 2. Установка зависимостей

#### Вариант A: С Poetry (рекомендуется)

```bash
# Установите Poetry, если еще не установлен
curl -sSL https://install.python-poetry.org | python3 -

# Установите зависимости
poetry install

# Активируйте виртуальное окружение
poetry shell
```

#### Вариант B: С pip

```bash
# Создайте виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Установите зависимости
pip install -r requirements.txt
```

Подробнее о работе с Poetry см. [POETRY_MIGRATION.md](POETRY_MIGRATION.md)

### 3. Настройка Slack Bot

1. Перейдите на https://api.slack.com/apps
2. Создайте новое приложение (Create New App)
3. В разделе "OAuth & Permissions" добавьте Bot Token Scopes:
   - `chat:write` - для отправки сообщений
   - `channels:read` - для доступа к публичным каналам
   - `groups:read` - для доступа к приватным каналам
4. Установите приложение в workspace
5. Скопируйте "Bot User OAuth Token" (начинается с `xoxb-`)
6. Добавьте бота в нужные каналы

### 4. Настройка Asana Integration

1. Перейдите на https://app.asana.com/0/my-apps
2. Создайте Personal Access Token
3. Скопируйте токен для использования

### 5. Настройка TeamCity Token

1. Войдите в TeamCity
2. Перейдите в Profile → Access Tokens
3. Создайте новый токен с правами на чтение сборок

## ⚙️ Конфигурация

### Environment Variables

Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

Заполните переменные:

```bash
# TeamCity
TEAMCITY_URL=https://teamcity.your-company.com
TEAMCITY_TOKEN=your_teamcity_token

# Slack
SLACK_BOT_TOKEN=xoxb-your-bot-token

# Asana (optional)
ASANA_ACCESS_TOKEN=your_asana_token
```

### config/config.yaml

Настройте проекты, секции и маппинги:

```yaml
teamcity:
  builds:
    - group: "Build Group Name"
      configurations:
        - id: "BuildConfigId"
          name: "Display Name"
          branches: ["branch-name"]

slack:
  channels:
    - "#your-channel"
  report_title: "Daily Build Status Report"

asana:
  project_gid: "1234567890"  # Из URL проекта Asana
  project_name: "Issues Tracker"
  enabled: true
  exclude_completed: true
  
  # Маппинг секций на билды
  section_to_build_mapping:
    "Section Name": "Build Display Name"
    "Another Section": "Another Build"
```

## 🏃 Запуск

### Локальный запуск

#### С Poetry (рекомендуется)

```bash
# Активировать окружение и запустить
poetry shell
python src/main.py

# Или напрямую через Poetry
poetry run python src/main.py

# Или используя определенный скрипт
poetry run teamcity-reporter
```

#### С pip/venv

```bash
# Активировать виртуальное окружение
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Запустить приложение
python src/main.py
```

#### Тестирование компонентов

```bash
# С Poetry
poetry run python test_components.py

# С pip
python test_components.py
```

### Запуск через Docker 🐳

#### Вариант 1: Используя готовый скрипт (рекомендуется)

```bash
# Сборка образа
./docker-run.sh build

# Запуск контейнера (foreground)
./docker-run.sh run

# Запуск в фоне
./docker-run.sh run-detached

# Просмотр логов
./docker-run.sh logs

# Остановка
./docker-run.sh stop

# Очистка
./docker-run.sh clean
```

#### Вариант 2: Используя Makefile

```bash
# Сборка образа
make build

# Запуск контейнера
make run

# Запуск в фоне
make run-bg

# Просмотр логов
make logs

# Остановка
make stop

# Очистка
make clean
```

#### Вариант 3: Напрямую через Docker

```bash
# Сборка
docker build -t teamcity-slack-reporter:latest .

# Запуск
docker run --env-file .env teamcity-slack-reporter:latest
```

#### Вариант 4: Docker Compose

```bash
# Запуск
docker-compose up

# Запуск в фоне
docker-compose up -d

# Остановка
docker-compose down
```

### Настройка для cron/schedule

Для регулярного запуска добавьте в crontab:

```bash
# Ежедневно в 9:00
0 9 * * * cd /path/to/teamcity-slack-reporter && ./docker-run.sh run-detached

# Каждые 4 часа
0 */4 * * * cd /path/to/teamcity-slack-reporter && docker-compose up
```

Или используйте TeamCity Build Configuration (см. раздел "Настройка в TeamCity" ниже).

## 📊 Формат отчета в Slack

### TeamCity Section
```
📊 Daily Build Status Report
Generated: 2025-10-02 15:30 UTC
─────────────────────────────
Run Merge ✅ 5/5

✅ Fishdom `tmp/tech/vso-integration` →TC
✅ Last build: #90 10-01 02:08 17h ago | Success: 10-01 02:08
```

### Asana Section
```
🔧 Build Issues Tracker - Issues Status
Total: 45 | Open: 32 | Completed: ✅ 13 | Overdue: 🔴 3 | Unassigned: ⚠️ 8 | Stale: 🚨 5

📊 Tasks by Tech Project:
📌 Fishdom: 12/15 open (3 unassigned)
✅ GardenScapes: 0/8 open
⚠️ Homescapes: 7/10 open (2 unassigned)

🚨 Stale Tasks (need attention):
• Fix API timeout issue (Fishdom) [Merge Section] - 3 days old
• Investigate build failure (Homescapes) [Bundle Section] - 2 days old

⏰ Time-sensitive Tasks:
🔴 Database migration script (John Doe) - Due: Oct 1
⚠️ Update dependencies (Jane Smith) - Due: Oct 3
```

## 🔄 Настройка в TeamCity

### Создание Build Configuration

1. Создайте новый Build Configuration
2. Добавьте VCS Root с репозиторием
3. Настройте Build Steps:

```bash
# Step 1: Install Dependencies
pip install -r requirements.txt

# Step 2: Run Reporter
python src/main.py
```

### Настройка расписания

1. Перейдите в Triggers
2. Добавьте Schedule Trigger
3. Cron expression: `0 0 9 * * ?` (ежедневно в 9:00)

### Parameters

```
env.TEAMCITY_URL = %teamcity.serverUrl%
env.TEAMCITY_TOKEN = <token> (тип: password)
env.SLACK_BOT_TOKEN = <token> (тип: password)
env.ASANA_ACCESS_TOKEN = <token> (тип: password)
```

## 🐛 Отладка

### Debug режим

В `src/main.py`:

```python
logging.basicConfig(
    level=logging.DEBUG,  # Вместо INFO
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Проверка отдельных компонентов

```python
python test_components.py
```

## 📝 Структура проекта

```
teamcity-slack-reporter/
├── src/
│   ├── main.py                # Главный файл
│   ├── teamcity_client.py     # TeamCity API клиент
│   ├── asana_client.py        # Asana API клиент
│   └── slack_reporter.py      # Slack форматирование и отправка
├── config/
│   └── config.yaml            # Конфигурация
├── test_components.py         # Тестирование компонентов
├── requirements.txt           # Зависимости
├── .env.example              # Пример переменных окружения
├── Dockerfile                # Docker образ
└── README.md                 # Документация
```

## 🎯 Особенности Asana интеграции

### Stale Tasks
Задачи считаются "stale" если:
- Созданы более 1 дня назад
- Не имеют исполнителя
- Находятся в начальном статусе (Todo/Backlog)

### Tech Project Field
Автоматически извлекается из custom fields Asana для группировки задач по техническим проектам.

### Section Mapping
Секции в Asana можно связать с конкретными билдами TeamCity через конфигурацию.

## 🤝 Contributing

1. Fork репозиторий
2. Создайте feature branch
3. Commit изменения
4. Push в branch
5. Создайте Pull Request

## 📄 Лицензия

MIT License

## 👥 Поддержка

При возникновении вопросов создайте Issue в репозитории.
