# LeadRadar AI

Русскоязычный SaaS MVP для обнаружения потенциальных клиентов в публичных комментариях.

**Comment → AI Analysis → Commercial Intent → Lead Score → Lead → CRM.**

## Быстрый запуск

Требования: Docker Engine / Docker Desktop с Linux containers и Docker Compose v2.

Из папки `leadradar`:

```bash
docker compose up --build
```

Откройте [приложение](http://localhost:3000) и [Swagger API](http://localhost:8000/docs).
Создайте аккаунт и проект. При создании первого проекта можно сразу создать Workspace.
Добавьте услуги, источник и нажмите **Синхронизировать**. Сбор, анализ и правила выполняются в фоне.

Compose запускает Next.js, FastAPI, Celery, PostgreSQL 16 и Redis 7. Одноразовый init-контейнер генерирует секреты в Docker volume; фиксированных паролей в коде нет. Backend применяет Alembic migrations перед запуском. Порты привязаны к `127.0.0.1`, базы и Redis наружу не публикуются.

Для демонстрационных данных в другом терминале:

```bash
docker compose exec backend python -m app.seed
```

Команда создаст пользователя `demo@leadradar.ai`, Workspace «Студия Пространство», проект «Ремонт квартир — Астана», 16 комментариев, 16 анализов и 12 лидов: 7 горячих, 4 тёплых, 1 холодный. Пароль генерируется и выводится **только при первом создании**; сохраните его. Повторный seed не меняет существующие данные или пароль. При необходимости задайте собственный `DEMO_PASSWORD` в `.env` до первого seed. В production seed запрещён.

## Что реализовано

- JWT access token на 15 минут; Argon2; HttpOnly refresh cookie; ротация и отзыв refresh token; регистрация, вход, выход, профиль.
- Workspace и роли OWNER/MEMBER. Доступ к объектам проверяется через принадлежность Workspace, включая задания, интеграции и назначения лидов.
- CRUD проектов и услуг, мастер из четырёх шагов; управление источниками, пауза и синхронизация.
- Mock и YouTube connectors с нормализованными публикациями и комментариями. Дедупликация ограничениями БД.
- Отдельные AI providers: демонстрационный классификатор и LLM с chat-completions совместимым API. Pydantic JSON schema, один повтор невалидного ответа, изоляция ошибок комментариев.
- Backend scoring по признакам, а не по оценке LLM; температуры и порог создания лида настраиваются.
- Лиды с пагинацией и фильтрами по проекту, статусу, температуре, score, платформе, намерению, географии, тексту и датам. Карточка, заметки и ответственный.
- Dashboard: метрики, динамика, источники, намерения, температуры и последние горячие лиды. Метрики за всё время, выбранный период относится к графику.
- Mock CRM, Bitrix24, ручная и автоматическая передача, webhook на разрешённые хосты. Ключи интеграций шифруются Fernet и не выдаются API.
- Celery jobs, retry/backoff, ограниченная конкурентность анализа, восстановление передачи от анализа к автоматизации после сбоя.
- Состояния загрузки, ошибок, отсутствия данных; уведомления; адаптивное меню и интерфейс.

## Архитектура

Модульный монолит. HTTP routes принимают и валидируют данные, services выполняют сценарии и авторизацию, repositories предоставляют операции с БД. Для сложных выборок SQLAlchemy queries находятся внутри сервисов, а не HTTP handlers.

```text
backend/app/
  core/           конфигурация, БД, безопасность, ошибки
  models/         SQLAlchemy: UUID, связи, ограничения и индексы
  schemas/        входные данные и строгий AI output
  repositories/   операции с моделями
  services/       SaaS, ingestion, scoring, leads, CRM, automation
  integrations/   social / ai / crm: интерфейсы и реализации
  api/routes/     тонкие HTTP handlers
  workers/        конфигурация Celery
  tasks/          orchestration и восстановление заданий
  seed.py         демонстрационные данные
frontend/
  app/            Next.js App Router
  components/     общий layout, session/query providers и UI
  features/       отдельные модули страниц
  hooks/          отслеживание фоновых заданий
  lib/            типы, API client и словарь меток
```

Новый social provider реализует `SocialConnector` и регистрируется в factory. Новый AI provider реализует `AIProvider`, новый CRM — `CRMConnector`. Бизнес-логика не зависит от YouTube или конкретной LLM. Для будущей локализации есть общий словарь доменных меток; тексты страниц пока русские и потребуют выноса в locale-файлы при добавлении нового языка.

## Настройка окружения

Скопируйте `.env.example` в `.env` в корне перед запуском Compose, если меняете параметры. Без `.env` запускается development с mock-провайдерами. Реальные ключи в git не добавляйте.

| Переменная | Назначение |
|---|---|
| `APP_ENV` | `development` или `production` |
| `JWT_SECRET` | Случайный секрет длиной не меньше 32 символов; обязателен в production |
| `ENCRYPTION_KEY` | Fernet key; обязателен в production |
| `COOKIE_SECURE` | `true` для HTTPS production |
| `FRONTEND_URL` | Точный origin frontend для CORS и проверки refresh/logout |
| `AI_PROVIDER` | `mock` или `llm` |
| `AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL` | Настройки server-side LLM API |
| `YOUTUBE_API_KEY` | YouTube Data API v3 key |
| `AI_BATCH_SIZE` | Размер пакета, по умолчанию 20 |
| `AI_MAX_CONCURRENCY` | Одновременных AI-запросов на job, по умолчанию 3 |
| `LEAD_THRESHOLD` | Порог создания лида, по умолчанию 40 |
| `WARM_THRESHOLD`, `HOT_THRESHOLD` | По умолчанию 50 и 80 |
| `WEBHOOK_ALLOWED_HOSTS` | Разрешённые администратором HTTPS-хосты через запятую |

В Compose `DATABASE_URL` и `REDIS_URL` задаются внутренними адресами сервисов; пароль PostgreSQL читается из файла в volume. При внешней БД измените эти параметры в Compose override. Не удаляйте volume с ключом шифрования отдельно от БД: сохранённые ключи интеграций без него нельзя расшифровать.

## Реальные интеграции

**YouTube.** Укажите API key и перезапустите backend/worker. Внешний ID источника — ID видео (11 символов) или канала `UC…` (24 символа), не полный URL. Канал обрабатывает последние 100 видео за синхронизацию. Комментарии и ответы пагинируются до конца; действуют лимиты Google API. Без ключа источник явно отмечается как демо. Private/deleted videos, disabled comments и ошибки квоты отображаются как ошибка задания/источника.

**LLM.** `AI_PROVIDER=llm`, `AI_API_KEY`, `AI_MODEL`, `AI_BASE_URL`. Используются `/chat/completions`, `response_format=json_object` и локальная строгая валидация. Провайдер должен поддерживать этот формат. При ошибке реального провайдера приложение не подменяет результат mock-анализом. Prompt хранится отдельно, комментарии считаются недоверенными данными, итоговый score считает backend.

**Bitrix24.** На странице «Интеграции» введите входящий HTTPS webhook облачного Bitrix24 с правами CRM. URL проверяется по доменам Bitrix24, credentials проверяются перед сохранением. Используются актуальные [`crm.item.*` с entityTypeId=1](https://apidocs.bitrix24.com/api-reference/crm/leads/index.html). Перед созданием выполняется поиск по `originatorId/originId` для восстановления после неопределённого ответа. У лида хранится один результат CRM-синхронизации; перенос уже переданного лида между разными CRM в MVP не поддерживается.

**Webhook.** Добавьте хост в `WEBHOOK_ALLOWED_HOSTS`, подключите URL как интеграцию, выберите её в правиле. Redirects запрещены. Отправляется `Idempotency-Key`; принимающий сервис должен обеспечивать идемпотентность. Webhooks имеют семантику at-least-once.

Телефоны, email и закрытые контакты не угадываются. Неизвестные контакты в CRM payload равны `null`.

## Локальная разработка без Docker

Python 3.12+, Node.js 22+, pnpm 11.19.0. PostgreSQL/Redis рекомендуются; для быстрой проверки UI предусмотрены SQLite и встроенный фоновый executor **только в development**.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt -c requirements.lock
alembic upgrade head
python -m app.seed
```

В PowerShell:

```powershell
$env:TASK_ALWAYS_EAGER='true'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

В Linux/macOS:

```bash
TASK_ALWAYS_EAGER=true python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Название `TASK_ALWAYS_EAGER` здесь означает development executor; API всё равно возвращает `202` сразу. Для настоящего Celery оставьте флаг выключенным и запустите:

```bash
celery -A app.workers.celery_app:celery worker --loglevel=INFO --concurrency=2
```

В другом терминале:

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Frontend обращается к same-origin `/api`, Next.js проксирует запросы в `BACKEND_URL` (по умолчанию `http://localhost:8000`). Access token хранится только в памяти браузера, refresh — в HttpOnly cookie. Для native production-сборки:

```bash
pnpm build
pnpm start
```

## Миграции и проверки

```bash
cd backend
alembic upgrade head
alembic current
python -m pytest -q
```

Миграция содержит явный снимок схемы. Для новой миграции: `alembic revision --autogenerate -m description`, затем проверьте сгенерированный код. `Base.metadata.create_all` используется только в тестах.

```bash
cd frontend
pnpm typecheck
pnpm build
pnpm exec prettier --check app components features hooks lib
```

Сквозная проверка уже запущенного deployment:

```bash
python scripts/smoke.py --base http://localhost:8000 --require-ready
```

Для development без Redis уберите `--require-ready`. Smoke создаёт отдельного тестового пользователя/Workspace, выполняет полный pipeline и удаляет только собственный Workspace после успешной проверки. Тестовый аккаунт остаётся для аудита.

GitHub Actions workflow включает backend tests, frontend build, Compose и smoke. В этой локальной среде Docker отсутствовал: Compose **не был запущен здесь**. Локальные миграции, SQLite, development background executor, API и браузерный workflow проверены. Реальные YouTube, LLM и Bitrix24 требуют ключей; сетевые контракты проверяются отдельно от live credentials.

## API и эксплуатационные границы MVP

- В форме источника и мастере проекта доступны Telegram-каналы, Telegram-группы, Instagram и TikTok. Принимаются публичный username или HTTPS-ссылка на аккаунт/канал/группу. Источники сохраняются со статусом подключения «Требуется подключение»; их синхронизация возвращает 409 до реализации соответствующего коннектора. Это не действующие парсеры этих платформ.
- У комментария хранится отдельный HTTPS permalink (`comment.url`); он отображается в списке и карточке лида, передаётся в CRM как `comment_url`. YouTube сохраняет ссылку на конкретный комментарий или ответ; старые YouTube-записи используют сохранённые внешние ID. Коннектор реальных данных обязан передать ссылку, иначе импорт останавливается. Демо-записи не получают вымышленных ссылок. Удалённые сообщения и ограниченный платформой доступ могут сделать оригинал недоступным.
- После обновления примените `alembic upgrade head` (в Compose выполняется при старте backend).

- Swagger: `/docs`; OpenAPI: `/openapi.json`; API prefix: `/api/v1`.
- `/health` проверяет процесс. `/ready` проверяет БД и Redis; без Redis возвращает 503, даже когда SQLite development workflow доступен.
- Rate limit: 120 запросов/мин/IP; login/register — 20/мин/IP. Redis общий для процессов. В development при его отсутствии используется in-memory fallback, production закрывает доступ с 503.
- Задания доступны через `GET /api/v1/jobs/{id}` только участникам Workspace. Failed comments можно повторно анализировать на странице источников.
- Нет автоматического расписания опроса: синхронизация запускается кнопкой/API. Celery Beat можно подключить позднее.
- Worker concurrency=2; каждый job ограничивает AI concurrency. При увеличении числа workers учитывайте суммарные лимиты провайдера.
- Для длинных больших каналов необходимы будущие улучшения: потоковое хранение, квотирование Workspace и разбиение sync на отдельные durable jobs. Текущий MVP загружает список комментариев публикации в память.
- Production разворачивайте за HTTPS reverse proxy, задав собственные секреты и `FRONTEND_URL`; настройте резервное копирование PostgreSQL и ключей. Платежи, email-verification, password reset и админ-панель не входят в это ТЗ.
- amoCRM/HubSpot и остальные социальные платформы обозначены как будущие интеграции; не имитируют действующее подключение.
