# Деплой Actual FACEIT на Railway — полная инструкция

## Что тебе нужно
- Аккаунт на [railway.app](https://railway.app) (бесплатно, $5 кредит каждый месяц)
- Telegram Bot Token (`BOT_TOKEN`) от [@BotFather](https://t.me/BotFather)
- Архив `card_generator_v3.tar.gz`
- GitHub аккаунт (Railway деплоит через него)

---

## Архитектура

```
Telegram → Bot (Railway сервис #1) → card-generator (Railway сервис #2) → PNG
                      ↓
               PostgreSQL (Railway DB)
```

Два отдельных сервиса — бот и генератор карточек.

---

## Часть 1 — Деплой card-generator

### 1.1 Подготовь файлы

Распакуй архив `card_generator_v3.tar.gz`. Создай файл `server.py`:

```python
# server.py — точка входа HTTP-сервера
import os, io
from flask import Flask, request, send_file
from card_generator_html import generate_profile_card

app = Flask(__name__)

@app.route("/profile", methods=["POST"])
def profile():
    data = request.get_json(force=True)
    buf = generate_profile_card(**data)
    buf.seek(0)
    return send_file(buf, mimetype="image/png")

@app.route("/health")
def health():
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
```

Добавь `flask` в `requirements.txt`:
```
playwright
flask
Pillow
```

Итоговая папка `card-generator/`:
```
Dockerfile
requirements.txt
server.py
card_templates.py
card_generator_html.py
```

### 1.2 Залей на GitHub

Создай репозиторий `card-generator` на github.com и залей все файлы.

### 1.3 Задеплой на Railway

1. Открой [railway.app](https://railway.app) → **New Project**
2. Выбери **Deploy from GitHub repo** → выбери `card-generator`
3. Railway найдёт `Dockerfile` и начнёт сборку (~5–10 минут, Playwright большой)
4. После деплоя: **Settings → Networking → Generate Domain**
5. Скопируй домен — понадобится для бота. Пример: `https://card-generator-xxxx.up.railway.app`

---

## Часть 2 — База данных PostgreSQL

1. В Railway → **New** → **Database** → **Add PostgreSQL**
2. Railway автоматически создаст переменную `DATABASE_URL` и привяжет к проекту
3. Нажми на базу данных → вкладка **Data** → можно посмотреть таблицы прямо в браузере

---

## Часть 3 — Деплой бота

### 3.1 Обнови бот для вызова card-generator

В `bot.py` найди все места где генерируется карточка и замени на:

```python
import os, requests

CARD_URL = os.environ.get("CARD_GENERATOR_URL", "http://localhost:8080")

def get_profile_card(user_data: dict) -> bytes:
    """Запрашивает PNG карточку у card-generator сервиса."""
    payload = {
        "username":          user_data["username"],
        "game_id":           user_data.get("game_id", ""),
        "user_id":           user_data["id"],
        "elo":               user_data.get("elo", 1000),
        "wins":              user_data.get("wins", 0),
        "losses":            user_data.get("losses", 0),
        "kills":             user_data.get("kills", 0),
        "deaths":            user_data.get("deaths", 0),
        "assists":           user_data.get("assists", 0),
        "is_premium":        user_data.get("is_premium", False),
        "is_admin":          user_data.get("is_admin", False),
        "is_verified":       user_data.get("is_verified", False),
        "global_rank":       user_data.get("global_rank", 0),
        "league":            user_data.get("league", "default"),
        "mvp_count":         user_data.get("mvp_count", 0),
        "join_date":         user_data.get("join_date", ""),
        "playtime_hours":    user_data.get("playtime_hours", 0),
        "map_stats":         user_data.get("map_stats", []),
        "recent":            user_data.get("recent", []),
        "leaderboard":       user_data.get("leaderboard", []),
        # Косметика из магазина (берётся из таблицы players)
        "active_frame":      user_data.get("active_frame"),
        "active_banner":     user_data.get("active_banner"),
        "active_background": user_data.get("active_background"),
    }
    resp = requests.post(f"{CARD_URL}/profile", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.content   # bytes PNG
```

### 3.2 Залей бота на GitHub

Создай репозиторий `actual-faceit-bot` с файлами:
```
bot.py
requirements.txt   (python-telegram-bot, psycopg2-binary, requests, aiohttp)
```

### 3.3 Задеплой на Railway

1. **New Project** → **Deploy from GitHub repo** → `actual-faceit-bot`
2. Вкладка **Variables** — добавь переменные:

| Ключ | Значение |
|------|----------|
| `BOT_TOKEN` | Токен от @BotFather |
| `DATABASE_URL` | Автоматически из PostgreSQL (если в одном проекте) |
| `CARD_GENERATOR_URL` | `https://card-generator-xxxx.up.railway.app` |

3. Нажми **Deploy** — бот запустится

---

## Проверка

После деплоя:

```
# Проверь health card-generator
curl https://card-generator-xxxx.up.railway.app/health
# Должно вернуть: ok

# Логи бота
Railway Dashboard → сервис бота → вкладка Logs
```

В Telegram напиши боту `/start` — должен ответить.

---

## Частые проблемы

| Проблема | Решение |
|----------|---------|
| Сборка падает на Playwright | Dockerfile из архива уже настроен. Не меняй его |
| `DATABASE_URL` не работает | Формат: `postgresql://user:pass@host:port/dbname` — без кавычек |
| Бот не отвечает | Проверь `BOT_TOKEN`. Один токен — один процесс, не запускай бота дважды |
| Карточка генерируется ~3 сек | Нормально — Playwright греется на первом запросе |
| OOM (нехватка памяти) | В Railway → сервис → Settings → увеличь Memory limit до 1 GB |

---

## Обновление после изменений

```bash
# Обновил card_templates.py или card_generator_html.py?
# Просто сделай git push в репозиторий card-generator
# Railway пересоберёт автоматически

git add card_templates.py card_generator_html.py
git commit -m "update card style"
git push
```

Railway деплоит автоматически при каждом `git push` в main-ветку.

---

## Стоимость

| Plan | Цена | Что включено |
|------|------|--------------|
| Hobby (бесплатно) | $0 + $5 кредит/мес | ~500 часов, 512 MB RAM |
| Pro | $20/мес | Неограниченно, 8 GB RAM |

Для бота с небольшой нагрузкой хватает Hobby плана.
