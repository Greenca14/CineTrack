import { useState } from 'react'
import type { FilmSearchItem } from '../api'

type FilmPosterProps = {
  film: FilmSearchItem
  onOpen: (film: FilmSearchItem) => void
}

export function FilmPoster({ film, onOpen }: FilmPosterProps) {
  const [imageFailed, setImageFailed] = useState(false)
  const hasPoster = Boolean(film.poster_url && !imageFailed)
  const rating =
    typeof film.rating_kp === 'number' ? film.rating_kp.toFixed(1) : null

  return (
    <article
      aria-label={`Открыть карточку фильма «${film.title}»`}
      className="film-card film-card-clickable"
      onClick={() => onOpen(film)}
      onKeyDown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          onOpen(film)
        }
      }}
      role="button"
      tabIndex={0}
    >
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
        <span className="film-open-hint">Подробнее и действия →</span>
      </div>
    </article>
  )
}
