import { useState } from 'react'
import type { FilmSearchItem } from '../api'
import { useOpenFilm } from '../context/FilmDialogContext'

function plural(count: number, one: string, few: string, many: string) {
  const mod10 = count % 10
  const mod100 = count % 100
  if (mod10 === 1 && mod100 !== 11) return one
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few
  return many
}

export function FilmPoster({ film }: { film: FilmSearchItem }) {
  const openFilm = useOpenFilm()
  const [imageFailed, setImageFailed] = useState(false)
  const hasPoster = Boolean(film.poster_url && !imageFailed)
  const rating =
    typeof film.rating_kp === 'number' ? film.rating_kp.toFixed(1) : null
  const episodes = film.episodes
    ? `${film.episodes} ${plural(film.episodes, 'серия', 'серии', 'серий')}`
    : null

  return (
    <article
      aria-label={`Открыть карточку фильма «${film.title}»`}
      className="film-card film-card-clickable"
      onClick={() => openFilm(film)}
      onKeyDown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          openFilm(film)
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
        {film.is_series && <span className="series-badge">СЕРИАЛ</span>}
        {rating && <span className="film-rating">★ {rating}</span>}
      </div>
      <div className="film-info">
        <h3 title={film.title}>{film.title}</h3>
        <p className="film-year">
          {film.year ?? 'Год неизвестен'}
          {film.year_end && film.year_end !== film.year ? `–${film.year_end}` : ''}
          {film.is_series
            ? episodes
              ? ` · ${episodes}`
              : film.episode_runtime
                ? ` · ${film.episode_runtime} мин/серия`
                : ''
            : film.runtime
              ? ` · ${film.runtime} мин`
              : ''}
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
