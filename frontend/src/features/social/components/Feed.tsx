import { useState } from 'react'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { useOpenFilm } from '../../films/context/FilmDialogContext'
import { useFeed } from '../hooks/useSocial'

type FeedProps = {
  onOpenProfile: (username: string) => void
}

const PAGE_SIZE = 20

function formatDate(value: string) {
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date(`${value}T00:00:00`))
}

export function Feed({ onOpenProfile }: FeedProps) {
  const [page, setPage] = useState(0)
  const openFilm = useOpenFilm()
  const feed = useFeed(PAGE_SIZE, page * PAGE_SIZE)

  return (
    <section className="feed-section" aria-labelledby="feed-title">
      <div className="feed-heading">
        <div>
          <p className="search-kicker">КИНОСМОТРЕНИЯ ВАШИХ ДРУЗЕЙ</p>
          <h2 id="feed-title">Лента</h2>
          <p className="search-description">
            Новые впечатления от людей, на которых вы подписаны.
          </p>
        </div>
      </div>

      {feed.isLoading && (
        <div className="diary-state">
          <span className="loading-mark" />
          <span>Загружаем ленту…</span>
        </div>
      )}

      {feed.isError && (
        <div className="diary-state diary-error" role="alert">
          <p>{getApiErrorMessage(feed.error, 'Не удалось загрузить ленту.')}</p>
          <button className="text-button" onClick={() => void feed.refetch()} type="button">
            Повторить
          </button>
        </div>
      )}

      {feed.isSuccess && feed.data.results.length === 0 && (
        <div className="diary-state">
          <span className="placeholder-mark" aria-hidden="true">C</span>
          <p>Пока тихо</p>
          <span>Подпишитесь на кинолюбителей — их просмотры появятся здесь.</span>
        </div>
      )}

      {feed.isSuccess && feed.data.results.length > 0 && (
        <>
          <div className="feed-list" aria-busy={feed.isFetching}>
            {feed.data.results.map(({ username, entry }) => (
              <article className="feed-item" key={`${entry.id}-${username}`}>
                <div className="feed-avatar" aria-hidden="true">
                  {username.slice(0, 1).toUpperCase()}
                </div>
                <div className="feed-item-content">
                  <p className="feed-activity">
                    <button
                      className="feed-profile-link"
                      onClick={() => onOpenProfile(username)}
                      type="button"
                    >
                      @{username}
                    </button>
                    {' '}посмотрел фильм
                    {' '}
                    <span>{formatDate(entry.watched_at)}</span>
                  </p>
                  <div className="feed-film">
                    <div className="feed-poster">
                      <button
                        aria-label={`Подробнее о фильме «${entry.film.title}»`}
                        className="poster-open"
                        onClick={() => openFilm(entry.film)}
                        type="button"
                      >
                        {entry.film.poster_url ? (
                          <img
                            alt=""
                            loading="lazy"
                            src={entry.film.poster_url}
                          />
                        ) : (
                          <span aria-hidden="true">C</span>
                        )}
                      </button>
                    </div>
                    <div className="feed-film-info">
                      <h3>
                        <button
                          className="film-title-button"
                          onClick={() => openFilm(entry.film)}
                          type="button"
                        >
                          {entry.film.title}
                        </button>
                      </h3>
                      <p>
                        {entry.film.year ?? 'Год неизвестен'}
                        {entry.film.is_series && <span className="series-chip">СЕРИАЛ</span>}
                        {entry.is_rewatch && <span className="rewatch-badge">ПЕРЕСМОТР</span>}
                      </p>
                      {entry.rating != null && (
                        <span className="feed-rating">★ {entry.rating}/10</span>
                      )}
                      {entry.review && <blockquote>{entry.review}</blockquote>}
                    </div>
                  </div>
                </div>
              </article>
            ))}
          </div>

          <nav className="pagination" aria-label="Страницы ленты">
            <button
              className="page-button"
              disabled={page === 0 || feed.isFetching}
              onClick={() => setPage((current) => Math.max(0, current - 1))}
              type="button"
            >
              Назад
            </button>
            <span>Страница {page + 1}</span>
            <button
              className="page-button"
              disabled={feed.isFetching || feed.data.results.length < PAGE_SIZE}
              onClick={() => setPage((current) => current + 1)}
              type="button"
            >
              Далее
            </button>
          </nav>
        </>
      )}
    </section>
  )
}
