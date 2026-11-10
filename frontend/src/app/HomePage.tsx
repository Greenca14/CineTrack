import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FilmSearch } from '../features/films/components/FilmSearch'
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
    <main className="home-shell">
      <header className="home-header">
        <div className="brand" aria-label="CineTrack">
          <span className="brand-mark" aria-hidden="true">C</span>
          <span>cine<span className="brand-accent">track</span></span>
        </div>
        <button className="logout-button" onClick={handleLogout} type="button">
          Выйти
        </button>
      </header>
      <section className="home-content">
        <p className="app-kicker">ВАШЕ КИНОПРОСТРАНСТВО</p>
        <h1>
          {username ? `Добро пожаловать, ${username}.` : 'Истории,'}
          <br />
          которые <span>остаются.</span>
        </h1>
        <p className="app-description">
          Ищите фильмы в каталоге, чтобы начать собирать свою личную киноисторию.
        </p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <FilmSearch />
      </section>
    </main>
  )
}
