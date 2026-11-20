# Система управління автопарком — Backend

REST API інформаційної системи для обліку, контролю та оптимізації роботи автопарку підприємства
(курсовий проєкт). Фронтенд (React) розроблено окремо і працює за спільним контрактом API.

## Можливості

- **Автомобілі** — реєстрація (марка, модель, рік, VIN, держномер, тип пального, технічний стан, пробіг), історія авто.
- **Водії** — посвідчення (номер, категорії, термін дії), стаж, медогляди, статус.
- **Поїздки** — облік використання транспорту (дата виїзду/повернення, водій, маршрут, пробіг);
  життєвий цикл `planned → in_progress → completed | cancelled` з перевіркою бізнес-правил.
- **Технічне обслуговування** — планування, початок і завершення ТО; автоматичне створення витрати.
- **Витрати** — паливо, ремонт, страхування, ТО, інше.
- **Страхування** — поліси ОСЦПВ (OSAGO) та КАСКО; автоматичний облік вартості поліса у витратах.
- **Сповіщення** — про необхідність ТО (за датою та за пробігом), закінчення страховки,
  посвідчення водія та медогляду. Перевірка виконується під час старту і щогодини у фоні.
- **Звіти** (JSON / CSV) — завантаженість автомобілів, витрати на утримання, аналітика використання за період.
- **Дашборд**, **адмін-частина** (користувачі, налаштування інтервалів нагадувань).
- Ролі: `admin` (повний доступ) та `dispatcher` (поїздки, ТО, витрати, сповіщення, перегляд).

## Технології

Python 3.12 · FastAPI · SQLAlchemy 2.x (типізовані `Mapped[]`) · SQLite · Pydantic v2 ·
JWT (PyJWT) · bcrypt · pytest + httpx `TestClient`.

## Структура

```
app/
  api/            # REST-контролери (тонкі) + DI-залежності (deps.py)
    v1/           # роутери: auth, users, vehicles, drivers, trips, maintenance, expenses,
                  #          insurance, notifications, system (settings/dashboard/reports)
  core/           # конфігурація (Singleton), БД, безпека (JWT, bcrypt), винятки
  domain/         # доменна логіка: State (поїздки), Chain of Responsibility (валідація), Observer (події)
  models/         # ORM-моделі SQLAlchemy
  repositories/   # доступ до даних: BaseRepository[T], QueryBuilder (Builder)
  schemas/        # DTO (Pydantic)
  services/       # бізнес-логіка: сервіси, Facade, Strategy/Composite (сповіщення),
                  # Template Method + Factory (звіти), експорт (Strategy), Singleton налаштувань
  seed.py         # початкові дані
  main.py         # точка входу, lifespan, фонова перевірка сповіщень
tests/            # pytest
docs/             # архітектура, UML (PlantUML + Mermaid)
```

Детально про архітектуру та шаблони проєктування — [docs/architecture.md](docs/architecture.md),
діаграми — [docs/diagrams.md](docs/diagrams.md).

## Запуск

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- API: <http://localhost:8000/api/v1>
- Swagger UI: <http://localhost:8000/docs>
- CORS дозволено для всіх origins (`*`), методів і заголовків.

Під час першого запуску створюється файл `fleet.db` і заповнюється демонстраційними даними
(8 автомобілів, 6 водіїв, поїздки за останні ~60 днів між містами України, ТО, витрати, поліси).
Перестворити базу: `python -m app.seed --reset`.

### Облікові записи за замовчуванням

| Роль        | Логін        | Пароль          |
|-------------|--------------|-----------------|
| Адміністратор | `admin`      | `admin123`      |
| Диспетчер   | `dispatcher` | `dispatcher123` |

### Змінні середовища (необов'язково, префікс `FLEET_`)

| Змінна | За замовчуванням | Опис |
|---|---|---|
| `FLEET_DATABASE_URL` | `sqlite:///./fleet.db` | рядок підключення до БД |
| `FLEET_SECRET_KEY` | (dev-ключ) | ключ підпису JWT |
| `FLEET_SEED_DEMO_DATA` | `true` | заповнювати демо-даними порожню БД |
| `FLEET_ENABLE_SCHEDULER` | `true` | фонова щогодинна перевірка сповіщень |

## Тести

```powershell
.venv\Scripts\python -m pytest
```

Тести використовують ізольовану in-memory SQLite базу, яка перестворюється для кожного тесту.
Покрито: автентифікацію, права доступу, ланцюжок валідації поїздок, переходи станів,
події (витрати після ТО/страховки, пробіг), сповіщення (створення та відсутність дублікатів),
усі звіти у форматах JSON і CSV, дашборд.

## Приклади запитів

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
     -H "Content-Type: application/json" \
     -d '{"username":"admin","password":"admin123"}'

curl http://localhost:8000/api/v1/dashboard -H "Authorization: Bearer <token>"
curl "http://localhost:8000/api/v1/reports/costs?format=csv" -H "Authorization: Bearer <token>" -o costs.csv
```
