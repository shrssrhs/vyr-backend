# VYR — Brand Marketplace MVP

Псевдо-ecommerce вітрина бренду одягу. Клієнт збирає кошик, заповнює форму доставки — бекенд зберігає замовлення і надсилає сповіщення адміністратору в Telegram.

---

## Стек

**Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), PostgreSQL, asyncpg  
**Frontend:** React 18, Vite, Tailwind CSS 3, Zustand, Axios  
**Auth:** JWT (python-jose), bcrypt (passlib)

---

## Структура проекту

```
VYR_backend/
├── main.py                # точка входу, CORS, StaticFiles
├── config.py              # налаштування через .env
├── database.py            # async SQLAlchemy engine + session
├── auth.py                # JWT токени, залежність require_admin
├── models.py              # ORM моделі
├── router.py              # POST /orders/
├── products_router.py     # GET /products/, POST /products/{id}/images
├── admin_router.py        # /admin/* — повний CRUD + авторизація
├── init_db.py             # одноразове створення таблиць
├── static/images/         # завантажені фото товарів
└── .env

vyr-frontend/
├── src/
│   ├── components/
│   │   ├── Navigation.jsx
│   │   ├── Hero.jsx
│   │   ├── ProductGrid.jsx
│   │   ├── ProductCard.jsx
│   │   ├── ProductDetail.jsx
│   │   ├── CartPanel.jsx
│   │   └── OrderForm.jsx
│   ├── admin/
│   │   ├── Admin.jsx
│   │   ├── AdminLogin.jsx
│   │   ├── AdminPanel.jsx
│   │   └── api.js
│   ├── store/cartStore.js
│   └── data/products.js
└── .env
```

---

## Запуск локально

### Backend
```bash
cd VYR_backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python init_db.py
uvicorn main:app --reload
# → http://127.0.0.1:8000
# → http://127.0.0.1:8000/docs  (Swagger UI)
```

### Frontend
```bash
cd vyr-frontend
npm install
npm run dev
# → http://localhost:5173        (сайт)
# → http://localhost:5173/admin  (адмінка)
```

### .env (backend)
```env
DATABASE_URL=postgresql+asyncpg://shopuser:password@localhost:5432/shop_db
DEBUG=true
SECRET_KEY=your-secret-key
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your-password
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
FRONTEND_URL=http://localhost:5173
```

---

## Що працює ✅

- [x] Каталог товарів з фото, розмірами, кольорами
- [x] Картка товару з каруселлю фото і вибором розміру
- [x] Перевірка наявності (stock_quantity), overlay "SOLD OUT"
- [x] Кошик (Zustand) — додати, видалити, змінити кількість
- [x] Форма замовлення з валідацією → POST /orders/
- [x] Dark / Light mode
- [x] Адмінка з логіном/паролем (JWT)
- [x] Адмінка: додавання/редагування товарів, категорій
- [x] Адмінка: завантаження та видалення фото
- [x] Адмінка: управління розмірами і залишками
- [x] Адмінка: перегляд замовлень, зміна статусу
- [x] Мобільна адаптація (основні екрани)

---

## Що не працює / заглушки ⚠️

- [ ] Навігація (SHOP / LOOKBOOK / ABOUT / CONTACT) — посилання не ведуть нікуди
- [ ] Telegram-сповіщення про замовлення — заглушка `send_telegram_notification()`
- [ ] Пошук товарів
- [ ] Фільтрація за категорією на сайті
- [ ] Секції "Нове" / "Популярне" на головній
- [ ] Сторінка Lookbook
- [ ] Сторінка About / Contact
- [ ] Захист адмінки від брутфорсу (rate limiting)
- [ ] Деплой на реальний сервер

---

## Наступні кроки (пріоритет)

1. **Telegram бот** — реальні сповіщення про замовлення
2. **Пошук і фільтри** — по категорії, ціні
3. **Деплой** — VPS + Nginx + SSL
4. **Lookbook / About** — контентні сторінки

---

## API ендпоінти

| Метод | Шлях | Опис |
|-------|------|------|
| GET | /products/ | Список активних товарів |
| POST | /orders/ | Створити замовлення |
| POST | /admin/login | Отримати JWT токен |
| GET | /admin/products | Всі товари (адмін) |
| POST | /admin/products | Створити товар |
| PATCH | /admin/products/{id} | Редагувати товар |
| DELETE | /admin/products/{id} | Видалити товар |
| POST | /admin/products/{id}/images | Завантажити фото |
| DELETE | /admin/images/{id} | Видалити фото |
| POST | /admin/products/{id}/variants | Додати розмір |
| PATCH | /admin/variants/{id} | Оновити залишок |
| DELETE | /admin/variants/{id} | Видалити розмір |
| GET | /admin/orders | Всі замовлення |
| PATCH | /admin/orders/{id}/status | Змінити статус |
| GET | /admin/categories | Список категорій |
| POST | /admin/categories | Створити категорію |