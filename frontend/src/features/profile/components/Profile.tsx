import { useState, type FormEvent } from 'react'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import {
  useFollowStatus,
  useFollowUser,
  useUnfollowUser,
} from '../../social/hooks/useSocial'
import { usePublicProfile, useUserStats, useYearCard } from '../hooks/useProfile'
import { StatsCharts } from './StatsCharts'
import { WatchHeatmap } from './WatchHeatmap'

function currentYear() {
  return new Date().getFullYear()
}

function formatJoinDate(value: string) {
  return new Intl.DateTimeFormat('ru-RU', {
    month: 'long',
    year: 'numeric',
  }).format(new Date(value))
}

export function Profile({
  currentUsername,
  initialUsername = '',
}: {
  currentUsername: string
  initialUsername?: string
}) {
  const defaultUsername = initialUsername || currentUsername
  const [usernameInput, setUsernameInput] = useState(defaultUsername)
  const [username, setUsername] = useState(defaultUsername)
  const [year, setYear] = useState(currentYear())
  const [yearCardError, setYearCardError] = useState('')
  const [followError, setFollowError] = useState('')
  const profile = usePublicProfile(username)
  const stats = useUserStats(username)
  const yearCard = useYearCard()
  const followStatus = useFollowStatus(username, username !== currentUsername)
  const followMutation = useFollowUser()
  const unfollowMutation = useUnfollowUser()
  const isOwnProfile = username !== '' && username === currentUsername

  // The parent re-mounts this component (key = requested or signed-in user),
  // so the initial state always matches the profile being opened.

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const normalized = usernameInput.trim().replace(/^@/, '').toLowerCase()
    setUsername(normalized)
  }

  async function downloadYearCard() {
    setYearCardError('')
    try {
      const blob = await yearCard.mutateAsync(year)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `cinetrack-${year}.png`
      document.body.append(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (error) {
      setYearCardError(
        getApiErrorMessage(error, 'Не удалось создать карточку года.'),
      )
    }
  }

  async function toggleFollow() {
    setFollowError('')
    try {
      if (followStatus.data?.is_following) {
        await unfollowMutation.mutateAsync(username)
      } else {
        await followMutation.mutateAsync(username)
      }
    } catch (error) {
      setFollowError(
        getApiErrorMessage(error, 'Не удалось изменить подписку. Попробуйте ещё раз.'),
      )
    }
  }

  return (
    <section className="profile-section" aria-labelledby="profile-section-title">
      <div className="profile-search-header">
        <div>
          <p className="search-kicker">
            {isOwnProfile ? 'ВАШ ПРОФИЛЬ' : 'КИНОИСТОРИЯ'}
          </p>
          <h2 id="profile-section-title">
            {isOwnProfile ? 'Ваш профиль и статистика' : 'Профиль и статистика'}
          </h2>
          <p className="search-description">
            {isOwnProfile
              ? 'Введите @username, чтобы посмотреть профиль другого киномана.'
              : 'Найдите профиль по username и посмотрите киноитоги.'}
          </p>
        </div>
      </div>

      <div className="profile-lookup-row">
        <form className="profile-lookup" onSubmit={handleSubmit}>
          <label className="profile-username-field">
            <span className="sr-only">Имя пользователя</span>
            <span aria-hidden="true">@</span>
            <input
              autoComplete="off"
              maxLength={50}
              minLength={3}
              pattern="[a-zA-Z0-9_.-]{3,50}"
              placeholder="найти другого пользователя"
              required
              value={usernameInput}
              onChange={(event) => setUsernameInput(event.target.value)}
            />
          </label>
          <button className="search-button" type="submit">Открыть профиль</button>
        </form>
        {currentUsername && !isOwnProfile && (
          <button
            className="profile-self-button"
            onClick={() => {
              setUsername(currentUsername)
              setUsernameInput(currentUsername)
            }}
            type="button"
          >
            Мой профиль
          </button>
        )}
      </div>

      {!username && (
        <div className="diary-state profile-prompt">
          <span className="placeholder-mark" aria-hidden="true">C</span>
          <p>Введите имя пользователя</p>
          <span>Профили открыты для просмотра без авторизации.</span>
        </div>
      )}

      {username && profile.isLoading && (
        <div className="diary-state">
          <span className="loading-mark" />
          <span>Загружаем профиль…</span>
        </div>
      )}

      {username && profile.isError && (
        <div className="diary-state diary-error" role="alert">
          <p>{getApiErrorMessage(profile.error, 'Не удалось загрузить профиль.')}</p>
          <button className="text-button" onClick={() => void profile.refetch()} type="button">
            Повторить
          </button>
        </div>
      )}

      {profile.isSuccess && (
        <>
          <section className="profile-card" aria-labelledby="public-profile-name">
            <div className="profile-avatar">
              {profile.data.avatar_url ? (
                <img
                  alt=""
                  src={profile.data.avatar_url}
                />
              ) : (
                <span aria-hidden="true">
                  {profile.data.username.slice(0, 1).toUpperCase()}
                </span>
              )}
            </div>
            <div className="profile-identity">
              <p className="search-kicker">ПРОФИЛЬ КИНОЛЮБИТЕЛЯ</p>
              <h3 id="public-profile-name">@{profile.data.username}</h3>
              {profile.data.bio && <p className="profile-bio">{profile.data.bio}</p>}
              <p className="profile-joined">
                С нами с {formatJoinDate(profile.data.created_at)}
              </p>
            </div>
            <div className="profile-social-counts">
              <div><strong>{profile.data.total_films}</strong><span>фильмов</span></div>
              <div><strong>{profile.data.followers_count}</strong><span>подписчиков</span></div>
              <div><strong>{profile.data.following_count}</strong><span>подписок</span></div>
            </div>
            {!isOwnProfile && (
              <div className="profile-follow-control">
                {followStatus.isLoading ? (
                  <span className="follow-loading">Проверяем подписку…</span>
                ) : followStatus.isError ? (
                  <button
                    className="text-button"
                    onClick={() => void followStatus.refetch()}
                    type="button"
                  >
                    Проверить подписку
                  </button>
                ) : (
                  <button
                    className={
                      followStatus.data?.is_following
                        ? 'follow-button following'
                        : 'follow-button'
                    }
                    disabled={followMutation.isPending || unfollowMutation.isPending}
                    onClick={() => void toggleFollow()}
                    type="button"
                  >
                    {followMutation.isPending || unfollowMutation.isPending
                      ? 'Сохраняем…'
                      : followStatus.data?.is_following
                        ? 'Вы подписаны'
                        : 'Подписаться'}
                  </button>
                )}
              </div>
            )}
          </section>
          {followError && (
            <p className="form-error follow-error" role="alert">{followError}</p>
          )}

          {stats.isLoading && (
            <div className="diary-state stats-loading">
              <span className="loading-mark" />
              <span>Считаем киноитоги…</span>
            </div>
          )}

          {stats.isError && (
            <div className="diary-state diary-error" role="alert">
              <p>{getApiErrorMessage(stats.error, 'Не удалось загрузить статистику.')}</p>
              <button className="text-button" onClick={() => void stats.refetch()} type="button">
                Повторить
              </button>
            </div>
          )}

          {stats.isSuccess && (
            <>
              <div className="profile-metrics">
                <article className="metric-card">
                  <span>ФИЛЬМОВ</span>
                  <strong>{stats.data.total_films}</strong>
                  <small>уникальных названий</small>
                </article>
                <article className="metric-card">
                  <span>ПРОСМОТРОВ</span>
                  <strong>{stats.data.total_views}</strong>
                  <small>всего записей</small>
                </article>
                <article className="metric-card">
                  <span>СРЕДНЯЯ ОЦЕНКА</span>
                  <strong>
                    {stats.data.average_rating == null
                      ? '—'
                      : stats.data.average_rating.toFixed(1)}
                  </strong>
                  <small>из 10 возможных</small>
                </article>
              </div>

              <StatsCharts stats={stats.data} />
              <WatchHeatmap entries={stats.data.heatmap} />

              <section className="stats-card genres-card" aria-labelledby="genres-title">
                <div className="stats-card-heading">
                  <div>
                    <p className="search-kicker">ЧАЩЕ ВСЕГО В КАДРЕ</p>
                    <h3 id="genres-title">Любимые жанры</h3>
                  </div>
                </div>
                {stats.data.top_genres.length > 0 ? (
                  <ol className="genre-ranking">
                    {stats.data.top_genres.map((genre, index) => {
                      const maxCount = stats.data.top_genres[0]?.count || 1
                      return (
                        <li key={genre.name}>
                          <span className="genre-rank">{String(index + 1).padStart(2, '0')}</span>
                          <span className="genre-name">{genre.name}</span>
                          <span className="genre-bar">
                            <span style={{ width: `${(genre.count / maxCount) * 100}%` }} />
                          </span>
                          <span className="genre-count">{genre.count}</span>
                        </li>
                      )
                    })}
                  </ol>
                ) : (
                  <p className="chart-empty">Добавьте фильмы в дневник, чтобы увидеть жанры.</p>
                )}
              </section>

              {isOwnProfile && (
                <section className="year-card-panel">
                  <div>
                    <p className="search-kicker">ВАШ КИНОГОД</p>
                    <h3>Соберите год в одну карточку</h3>
                    <p>Скачайте PNG с итогами ваших просмотров.</p>
                  </div>
                  <div className="year-card-controls">
                    <label>
                      <span className="sr-only">Год для карточки</span>
                      <input
                        max={currentYear()}
                        min={1900}
                        onChange={(event) => setYear(Number(event.target.value))}
                        type="number"
                        value={year}
                      />
                    </label>
                    <button
                      className="search-button"
                      disabled={yearCard.isPending || year > currentYear() || year < 1900}
                      onClick={() => void downloadYearCard()}
                      type="button"
                    >
                      {yearCard.isPending ? 'Готовим…' : 'Скачать PNG'}
                    </button>
                  </div>
                  {yearCardError && (
                    <p className="form-error year-card-error" role="alert">
                      {yearCardError}
                    </p>
                  )}
                </section>
              )}
            </>
          )}
        </>
      )}
    </section>
  )
}
