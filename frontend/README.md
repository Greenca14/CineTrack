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
