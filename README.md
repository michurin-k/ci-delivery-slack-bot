# TeamCity Slack Reporter

Автоматизированный инструмент для мониторинга статусов сборок TeamCity и отправки красивых отчетов в Slack каналы.

## 🚀 Возможности

- ✅ Мониторинг множества сборок TeamCity
- 🌳 Фильтрация по веткам
- 📊 Группировка сборок по категориям
- 🎨 Rich-форматирование с использованием Slack Block Kit
- 📨 Отправка в несколько Slack каналов
- 🔄 Запуск по расписанию через TeamCity
- 📝 Детальное логирование

## 📋 Требования

- Python 3.8+
- TeamCity с REST API доступом
- Slack Bot с правами на отправку сообщений

## 🛠 Установка

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd teamcity-slack-reporter
```

### 2. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 3. Настройка Slack Bot

1. Создайте Slack App: https://api.slack.com/apps
2. Добавьте Bot User
3. Установите следующие Bot Token Scopes:
   - `chat:write`
   - `chat:write.public`
4. Установите приложение в workspace
5. Скопируйте Bot User OAuth Token (начинается с `xoxb-`)

### 4. Настройка TeamCity токена

1. Войдите в TeamCity
2. Перейдите в Profile → Access Tokens
3. Создайте новый токен с правами на чтение сборок

## ⚙️ Конфигурация

### Environment переменные

```bash
export TEAMCITY_URL=https://teamcity.company.com
export TEAMCITY_TOKEN=your_teamcity_token_here
export SLACK_BOT_TOKEN=xoxb-your-slack-bot-token
```

### Файл config.yaml

Отредактируйте `config/config.yaml`:

```yaml
teamcity:
  builds:
    - group: "Название группы"
      configurations:
        - id: "BuildConfigurationId"  # ID из TeamCity
          name: "Отображаемое имя"
          branches: ["master", "develop"]  # Ветки для мониторинга

slack:
  channels:
    - "#channel-name"
  report_title: "Заголовок отчета"
```

## 🚀 Запуск

### Локальный запуск

```bash
cd src
python main.py
```

### Настройка в TeamCity

1. Создайте новую Build Configuration
2. Добавьте VCS Root (этот репозиторий)
3. Добавьте Build Step:

```
Runner Type: Command Line
Working directory: src
Script: |
  pip install -r ../requirements.txt
  python main.py
```

4. Добавьте Parameters:
   - `env.TEAMCITY_URL` = %teamcity.serverUrl%
   - `env.TEAMCITY_TOKEN` = <your-token> (тип: password)
   - `env.SLACK_BOT_TOKEN` = <slack-token> (тип: password)

5. Настройте Schedule Trigger:
   - Daily at: 09:00
   - Time zone: Your timezone

## 📊 Формат отчета в Slack

Отчет включает:
- 📊 Заголовок с датой и временем
- Группировку сборок по категориям
- Для каждой сборки:
  - ✅/❌/🔄 Статус последней сборки
  - 📅 Дата и время последней сборки
  - ✅ Дата последней успешной сборки
  - 🌳 Ветка
  - 🔗 Ссылка на сборку в TeamCity

## 🔧 Расширение функционала

### Добавление новых сборок

Просто добавьте новую конфигурацию в `config/config.yaml`:

```yaml
- id: "NewBuildId"
  name: "New Build"
  branches: ["master", "feature/*"]
```

### Добавление новых каналов

Добавьте канал в список `channels` в конфигурации:

```yaml
channels:
  - "#existing-channel"
  - "#new-channel"
```

## 📝 Логирование

Все логи выводятся в stdout, что позволяет их видеть в TeamCity Build Log.

Уровни логирования:
- INFO: Нормальная работа
- WARNING: Некритичные проблемы
- ERROR: Ошибки, требующие внимания

## 🐛 Отладка

Для детальной отладки можно изменить уровень логирования в `main.py`:

```python
logging.basicConfig(level=logging.DEBUG, ...)
```

## 🤝 Troubleshooting

### "TEAMCITY_TOKEN environment variable is required"
Убедитесь, что переменная окружения установлена правильно.

### "Failed to connect to TeamCity"
- Проверьте URL TeamCity
- Проверьте валидность токена
- Проверьте сетевую доступность

### "Failed to send to channel"
- Проверьте, что бот добавлен в канал
- Проверьте права бота (chat:write)
- Проверьте правильность имени канала (с #)

## 📄 Лицензия

MIT

## 👨‍💻 Автор

TeamCity Slack Reporter
