# CineTrack frontend

React, TypeScript, Vite, Tailwind CSS, React Router and TanStack Query.

## Запуск

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Фронтенд запускается на `http://localhost:5173`. Адрес FastAPI задаётся через
`VITE_API_URL`; по умолчанию используется `http://localhost:8000`.

## Проверки

```powershell
npm run lint
npm run build
```

Базовая структура разделяет приложение (`src/app`), общие библиотеки
(`src/shared`) и бизнес-функции (`src/features`). Реализованы регистрация,
вход, выход и восстановление сессии через backend refresh-cookie.

Refresh-токен хранится только в HttpOnly cookie. Access-токен хранится в памяти
и автоматически обновляется при ответе API `401`. Для авторизации API и cookie
должен быть доступен по `VITE_API_URL`, а CORS бэкенда должен разрешать
`http://localhost:5173` с credentials.

Поиск фильмов использует `GET /films/search` (PoiskKino). Дневник подключён к
`/entries`: создание записи из найденного фильма, просмотр с пагинацией и
фильтром дат, редактирование и удаление. Оценка, отзыв, дата просмотра и
признак пересмотра отправляются в формате, ожидаемом FastAPI.

Watchlist и библиотека используют `/watchlist` и `/library`: фильм можно
добавить из поиска в список ожидания, менять статус просмотра и отметку
избранного в библиотеке, а также удалять элементы.

Публичный профиль и статистика загружаются через `/users/{username}` и
`/users/{username}/stats`: отображаются сводные показатели, жанры, месячный
график оценок и heatmap просмотров. Карточка года скачивается с
авторизованного `/me/year-card?year=...`.

Социальные функции используют `GET /users/{username}/follow` для статуса
подписки, `POST` и `DELETE /users/{username}/follow` для подписки/отписки,
а `/feed` — для ленты просмотров подписок.
