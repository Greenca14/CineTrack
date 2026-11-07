import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { useAuth } from '../hooks/useAuth'

type AuthPageProps = {
  mode: 'login' | 'register'
}

export function AuthPage({ mode }: AuthPageProps) {
  const isRegister = mode === 'register'
  const { isAuthenticated, isLoading, sessionError, login, register } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  if (isLoading) {
    return (
      <main className="session-loading" aria-label="Проверяем сессию">
        <span className="loading-mark" />
      </main>
    )
  }

  if (isAuthenticated) {
    return <Navigate to="/" replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setIsSubmitting(true)

    try {
      if (isRegister) {
        await register({ email, username, password })
      } else {
        await login({ email, password })
      }
      navigate('/', { replace: true })
    } catch (requestError) {
      setError(
        getApiErrorMessage(
          requestError,
          isRegister
            ? 'Не удалось создать аккаунт. Проверьте данные и повторите попытку.'
            : 'Не удалось войти. Проверьте почту и пароль.',
        ),
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="auth-shell">
      <section className="story-panel" aria-label="О CineTrack">
        <Link className="brand" to="/login" aria-label="CineTrack">
          <span className="brand-mark" aria-hidden="true">C</span>
          <span>cine<span className="brand-accent">track</span></span>
        </Link>
        <div className="story-copy">
          <p className="auth-kicker"><span /> ЛИЧНЫЙ КИНО-ДНЕВНИК</p>
          <h1>Истории,<br />которые остаются<br /><span>с тобой.</span></h1>
          <p className="story-description">
            Собирай свою коллекцию. Запоминай впечатления. Находи следующий фильм.
          </p>
        </div>
        <div className="story-bottom">
          <span className="story-line" />
          ТВОЯ ИСТОРИЯ. ТВОЙ КИНОДНЕВНИК.
        </div>
      </section>

      <section className="form-panel">
        <div className="mobile-brand">
          <span className="brand-mark" aria-hidden="true">C</span>
          <span>cine<span className="brand-accent">track</span></span>
        </div>

        <div className="auth-form-wrap">
          <div className="form-heading">
            <p className="form-kicker">
              {isRegister ? 'НАЧНИ СВОЮ ИСТОРИЮ' : 'СНОВА РАДЫ ВАС ВИДЕТЬ'}
            </p>
            <h2>{isRegister ? 'Создать аккаунт' : 'С возвращением'}</h2>
            <p>
              {isRegister
                ? 'Пара деталей — и можно вести свой кино-дневник.'
                : 'Войди, чтобы продолжить свой кино-дневник.'}
            </p>
          </div>

          {sessionError && (
            <p className="form-error session-error" role="status">{sessionError}</p>
          )}

          <form className="auth-form" onSubmit={handleSubmit}>
            {isRegister && (
              <label className="field">
                <span>Имя пользователя</span>
                <span className="input-wrap">
                  <input
                    autoComplete="username"
                    maxLength={50}
                    minLength={3}
                    pattern="[a-zA-Z0-9_.-]{3,50}"
                    placeholder="например, kinoman"
                    required
                    value={username}
                    onChange={(event) => setUsername(event.target.value)}
                  />
                </span>
                <span className="field-hint">
                  Латинские буквы, цифры, точка, дефис или подчёркивание
                </span>
              </label>
            )}

            <label className="field">
              <span>Электронная почта</span>
              <span className="input-wrap">
                <input
                  autoComplete="email"
                  maxLength={255}
                  placeholder="you@example.com"
                  required
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                />
              </span>
            </label>

            <label className="field">
              <span>Пароль</span>
              <span className="input-wrap">
                <input
                  autoComplete={isRegister ? 'new-password' : 'current-password'}
                  maxLength={72}
                  minLength={isRegister ? 8 : undefined}
                  placeholder={isRegister ? 'Не менее 8 символов' : 'Введите пароль'}
                  required
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
              </span>
            </label>

            {error && <p className="form-error" role="alert">{error}</p>}

            <button className="submit-button" type="submit" disabled={isSubmitting}>
              {isSubmitting
                ? 'Секунду…'
                : isRegister
                  ? 'Создать аккаунт'
                  : 'Войти в CineTrack'}
              {!isSubmitting && <span aria-hidden="true">→</span>}
            </button>
          </form>

          <p className="auth-switch">
            {isRegister ? 'Уже есть аккаунт?' : 'Впервые здесь?'}{' '}
            <Link to={isRegister ? '/login' : '/register'}>
              {isRegister ? 'Войти' : 'Создать аккаунт'}
            </Link>
          </p>
        </div>

        <footer className="form-footer">
          <span>© {currentYear} CineTrack</span>
          <span>Сделано для любителей кино</span>
        </footer>
      </section>
    </main>
  )
}

const currentYear = new Date().getFullYear()
