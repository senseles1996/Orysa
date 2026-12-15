# Оточення Orysa: dev, staging, production

| Оточення | Гілка | Образ | Дані |
| --- | --- | --- | --- |
| dev | локально / PR | `python3 app.py` | порожня SQLite у `./social.db` |
| staging | `main` | `ghcr.io/senseles1996/orysa:latest` | власний том `/data`, окремі змінні, `REGISTRATION_MODE=invite` |
| production | реліз-тег (рекомендовано) або `main` після зеленого staging | `ghcr.io/senseles1996/orysa:sha-<commit>` | власний том, дані користувачів |

## Правила
- Staging і production не діляться томом, секретами чи доменом.
- Дані production ніколи не копіюються в staging без анонімізації.
- Production закріплюємо на `sha-<commit>`, що пройшов staging, — тоді відкат
  це повторне розгортання попереднього sha.
- `scripts/railway_release.py` читає `ORYSA_BASE_URL`, тож той самий крок
  перевіряє staging і production.

## Створення staging у Railway (потрібні права редактора)
1. Environments → New Environment → `staging` (форк production без даних).
2. Сервіс `orysa` у staging: джерело `ghcr.io/senseles1996/orysa:latest`,
   новий Volume на `/data` (мінімальний розмір), власний домен.
3. Змінні — за BETA.md; усі секрети згенерувати заново, не копіювати з production.
4. Додати `RAILWAY_SERVICE_ID`/`RAILWAY_ENVIRONMENT_ID` як змінні репозиторію
   та `RAILWAY_API_TOKEN` як секрет GitHub (значення не потрапляють у чат).
Нові платні ресурси (додатковий том, репліки) потребують схвалення власника.

## Моніторинг
`ORYSA_BASE_URL=<url> python3 scripts/monitor.py` перевіряє `/health`, `/ready`,
швидкість відповіді та вільне місце на томі (поріг `MONITOR_DISK_WARN_MB`).
Шаблон CI зі щогодинним запуском — `deploy/github-ci.yml.example`.

## Перевірка випуску Orysa на Railway

У GitHub Actions ключ `RAILWAY_API_TOKEN` зберігається в Secrets, а
`RAILWAY_SERVICE_ID` і `RAILWAY_ENVIRONMENT_ID` у Variables. Токен проєкту
має належати потрібному середовищу. [Документація Railway](https://docs.railway.com/integrations/api)
описує заголовки для кожного типу токена.

Скрипт спочатку використовує Bearer. Після HTTP 401, 403 або однозначного
GraphQL UNAUTHENTICATED пробує Project-Access-Token для того самого сервісу.
У разі тайм-ауту спершу перевірте історію Deployments, бо запит міг спрацювати.
За подвійної відмови перевірте відповідність токена проєкту й середовищу, права
на сервіс та обидва ID. Не публікуйте значення токена або вміст відповіді API.

Після прийняття запиту скрипт звіряє /health, /ready, /static/revision.txt
і клієнтські файли з поточним комітом. Публікація Docker і прийняття запиту
самі по собі не підтверджують, що робоча версія оновилася. Якщо параметрів
бракує, workflow лише публікує образ і виводить попередження.
