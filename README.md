# Вкусно: API для макета №3

Готовый бэкенд для фронтенда на React и Redux: регистрация, вход, рецепты, поиск, фильтр, сортировка, страницы, сводка, советы, загрузка картинок.

## Как пользоваться

API работает в интернете, запускать ничего не нужно. Открой его адрес в браузере: появится Swagger. Под каждым запросом там есть готовый пример на Redux Toolkit.

1. Поставь библиотеки: `npm install @reduxjs/toolkit react-redux react-router-dom`
2. Скопируй в свой проект файлы из папки `react/`.
3. Создай файл `.env` с адресом API: `VITE_API_URL=https://АДРЕС-API`
4. Подключи `store` через `<Provider>` и вызывай запросы:

```jsx
import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { fetchRecipes } from './store/recipesSlice'

function List() {
  const dispatch = useDispatch()
  const { list, listStatus, listError } = useSelector((s) => s.recipes)

  useEffect(() => { dispatch(fetchRecipes()) }, [dispatch])

  if (listStatus === 'failed') return <p>{listError.message}</p>
  if (listStatus !== 'succeeded') return <p>Загрузка...</p>
  return list.items.map((item) => <p key={item.id}>{item.title}</p>)
}
```

Для списка сначала нужно войти: `await dispatch(login({ email, password })).unwrap()`.

Как собрать каждый экран макета, с размерами, цветами и кодом, написано в **[ПОДСКАЗКИ.md](ПОДСКАЗКИ.md)**.

## Аккаунт с готовыми данными

`alina@example.com` / `alina12345`: 24 записи, как в макете. Он общий для всех, поэтому в нём только смотри. Для создания, изменения и удаления зарегистрируй свой аккаунт.

## Запросы

| Метод | Адрес | Что делает | Вызов в Redux |
|---|---|---|---|
| POST | `/auth/register` | регистрация, сразу отдаёт токен | `register` |
| POST | `/auth/login` | вход | `login` |
| GET | `/me` | кто вошёл | `loadMe` |
| PATCH | `/me` | имя, почта, пароль | `updateMe` |
| GET | `/recipes?q=&category=&sort=&page=` | список (ещё есть `status` и `limit`) | `fetchRecipes` |
| GET | `/recipes/stats` | цифры и график | `fetchStats` |
| GET | `/recipes/:id` | одна запись, внутри `tips` | `fetchRecipe` |
| POST | `/recipes` | создать | `createRecipe` |
| PATCH | `/recipes/:id` | изменить | `updateRecipe` |
| DELETE | `/recipes/:id` | удалить | `deleteRecipe` |
| POST | `/recipes/:id/tips` | добавить совет | `addTip` |
| POST | `/upload` | загрузить картинку | `uploadImage` |

Все запросы, кроме регистрации и входа, требуют заголовок `Authorization: Bearer <token>`. Файл `api.js` добавляет его сам.

## База данных

```
users ──< recipes ──< tips
  └────────────────────<
```

| Таблица | Колонки |
|---|---|
| `users` | id, name, email, password_hash, created_at |
| `recipes` | id, user_id, title, subtitle, category, status, date, amount, description, image_url, planned_at, updated_at |
| `tips` | id, recipe_id, user_id, text, created_at |

Что значат общие имена колонок в этом проекте:

| Колонка | Поле в макете | Значения |
|---|---|---|
| title | Название | обязательно, до 120 символов |
| subtitle | Кухня | |
| category | Категория | Завтраки, Супы, Горячее, Десерты |
| status | Сложность | Легко, Средне, Сложно, Для шефа |
| date | Дата добавления | ГГГГ-ММ-ДД, без неё ставится сегодня |
| amount | Минут | целое число |
| description | Приготовление | до 500 символов |
| planned_at | «Приготовить» | ГГГГ-ММ-ДДTЧЧ:ММ, местное время |

Колонок `planned_at` и `updated_at` нет на экране «00 Задание». Они нужны, чтобы собрать плитку «Приготовить: в субботу, к 18:00» и надпись «Последняя правка: 13 января». Есть ещё служебная таблица `images` для загруженных картинок. Полная схема лежит в `schema.sql`.

## Для владельца API

Стек: FastAPI, SQLAlchemy, PostgreSQL. Хостинг: Vercel.

1. Подключи репозиторий к проекту на Vercel.
2. В проекте открой **Storage**, создай базу **Neon** и подключи её. Переменная `DATABASE_URL` появится сама.
3. Нажми **Redeploy**. Таблицы и готовые записи создадутся сами.

Без базы новые записи будут пропадать. У «Кадра» и «Вкусно» должны быть **разные** базы: в обеих есть таблица `users`.
