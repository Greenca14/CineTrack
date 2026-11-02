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
(`src/shared`) и бизнес-функции (`src/features`). Подключение авторизации и
сценариев API будет следующим этапом разработки.
