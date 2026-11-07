import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getApiErrorMessage } from '../shared/lib/apiError'
import { useAuth } from '../features/auth/hooks/useAuth'

export function HomePage() {
  const { username, logout } = useAuth()
  const navigate = useNavigate()
  const [error, setError] = useState('')

  async function handleLogout() {
    setError('')
    try {
      await logout()
      navigate('/login', { replace: true })
    } catch (logoutError) {
      setError(
        getApiErrorMessage(
          logoutError,
          'Не удалось завершить сессию на сервере. Попробуйте ещё раз.',
        ),
      )
    }
  }

  return (
    <main className="app-shell">
      <section className="app-card">
        <button className="logout-button" onClick={handleLogout} type="button">
          Выйти
        </button>
        <div className="brand" aria-label="CineTrack">
          <span className="brand-mark" aria-hidden="true">C</span>
          <span>cine<span className="brand-accent">track</span></span>
        </div>
        <p className="app-kicker">ВАШЕ КИНОПРОСТРАНСТВО</p>
        <h1>Истории,<br />которые <span>остаются.</span></h1>
        <p className="app-description">
          {username ? `Добро пожаловать, ${username}. ` : 'Вы вошли в CineTrack. '}
          Авторизация работает — следующим этапом подключим поиск фильмов через PoiskKino.
        </p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="app-stage">
          <span className="app-stage-dot" />
          ЭТАП 02 · АВТОРИЗАЦИЯ
        </div>
      </section>
    </main>
  )
}
