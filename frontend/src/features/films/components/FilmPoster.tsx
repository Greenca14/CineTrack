import { useState } from 'react'
import type { FilmSearchItem } from '../api'

type FilmPosterProps = {
  film: FilmSearchItem
  onAddToDiary: (film: FilmSearchItem) => void
  onAddToWatchlist: (film: FilmSearchItem) => Promise<void>
}

export function FilmPoster({
  film,
  onAddToDiary,
  onAddToWatchlist,
}: FilmPosterProps) {
  const [imageFailed, setImageFailed] = useState(false)
  const [isAddingToWatchlist, setIsAddingToWatchlist] = useState(false)
  const [watchlistMessage, setWatchlistMessage] = useState('')
  const hasPoster = Boolean(film.poster_url && !imageFailed)
  const rating =
    typeof film.rating_kp === 'number' ? film.rating_kp.toFixed(1) : null

  return (
    <article className="film-card">
      <div className="film-art">
        {hasPoster ? (
          <img
            alt={`Постер фильма «${film.title}»`}
            loading="lazy"
            onError={() => setImageFailed(true)}
            src={film.poster_url ?? undefined}
          />
        ) : (
          <div className="poster-fallback" aria-label="Постер отсутствует">
            <span aria-hidden="true">C</span>
            <small>CINETRACK</small>
          </div>
        )}
        {rating && <span className="film-rating">★ {rating}</span>}
      </div>
      <div className="film-info">
        <h3 title={film.title}>{film.title}</h3>
        <p className="film-year">
          {film.year ?? 'Год неизвестен'}
          {film.runtime ? ` · ${film.runtime} мин` : ''}
        </p>
        {film.genres.length > 0 && (
          <div className="genre-list">
            {film.genres.slice(0, 3).map((genre) => (
              <span key={genre}>{genre}</span>
            ))}
          </div>
        )}
        {film.description && (
          <p className="film-description">{film.description}</p>
        )}
        <button
          className="add-to-diary-button"
          onClick={() => onAddToDiary(film)}
          type="button"
        >
          + Добавить в дневник
        </button>
        <button
          className="add-to-watchlist-button"
          disabled={isAddingToWatchlist}
          onClick={async () => {
            setWatchlistMessage('')
            setIsAddingToWatchlist(true)
            try {
              await onAddToWatchlist(film)
              setWatchlistMessage('Добавлен в список')
            } catch (error) {
              setWatchlistMessage(
                error instanceof Error ? error.message : 'Не удалось добавить фильм',
              )
            } finally {
              setIsAddingToWatchlist(false)
            }
          }}
          type="button"
        >
          {isAddingToWatchlist ? 'Добавляем…' : '+ В список ожидания'}
        </button>
        {watchlistMessage && (
          <p
            className={watchlistMessage.startsWith('Добавлен') ? 'film-action-feedback' : 'film-action-feedback error'}
            role={watchlistMessage.startsWith('Добавлен') ? 'status' : 'alert'}
          >
            {watchlistMessage}
          </p>
        )}
      </div>
    </article>
  )
}
