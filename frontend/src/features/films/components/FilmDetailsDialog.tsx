import { useEffect, useState } from 'react'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { todayAsLocalDate } from '../../../shared/lib/date'
import type { FilmStatus } from '../../library/api'
import {
  useAddToLibrary,
  useAddToWatchlist,
} from '../../library/hooks/useUserFilms'
import type { FilmDetails, FilmSearchItem } from '../api'
import { useFilmDetails } from '../hooks/useFilmDetails'

const STATUS_OPTIONS: { value: FilmStatus; label: string }[] = [
  { value: 'planned', label: 'Хочу посмотреть' },
  { value: 'watching', label: 'Смотрю' },
  { value: 'watched', label: 'Просмотрено' },
  { value: 'on_hold', label: 'Отложено' },
  { value: 'dropped', label: 'Брошено' },
  { value: 'not_watched', label: 'Не смотрел' },
]

function plural(count: number, one: string, few: string, many: string) {
  const mod10 = count % 10
  const mod100 = count % 100
  if (mod10 === 1 && mod100 !== 11) return one
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few
  return many
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date(`${value.slice(0, 10)}T00:00:00`))
}

function formatNumber(value: number) {
  return new Intl.NumberFormat('ru-RU').format(value)
}

function yearRange(film: FilmSearchItem) {
  if (!film.year) return 'Год неизвестен'
  if (film.year_end && film.year_end !== film.year) {
    return `${film.year}–${film.year_end}`
  }
  return String(film.year)
}

function seriesSummary(
  film: FilmSearchItem,
  details: FilmDetails | undefined,
) {
  const parts = ['Сериал']
  const seasons = details?.seasons_count
  if (seasons) {
    parts.push(`${seasons} ${plural(seasons, 'сезон', 'сезона', 'сезонов')}`)
  }
  const episodes = film.episodes ?? details?.episodes
  if (episodes) {
    parts.push(`${episodes} ${plural(episodes, 'серия', 'серии', 'серий')}`)
  }
  if (film.episode_runtime) {
    parts.push(`${film.episode_runtime} мин/серия`)
  }
  return parts.join(' · ')
}

type FilmDetailsDialogProps = {
  film: FilmSearchItem
  onClose: () => void
  onAddToDiary: (film: FilmSearchItem) => void
}

export function FilmDetailsDialog({
  film,
  onClose,
  onAddToDiary,
}: FilmDetailsDialogProps) {
  const [status, setStatus] = useState<FilmStatus>('planned')
  const [watchedAt, setWatchedAt] = useState(todayAsLocalDate())
  const [feedback, setFeedback] = useState('')
  const [feedbackIsError, setFeedbackIsError] = useState(false)
  const [imageFailed, setImageFailed] = useState(false)
  const detailsQuery = useFilmDetails(film.kinopoisk_id)
  const addToWatchlist = useAddToWatchlist()
  const addToLibrary = useAddToLibrary()
  const details = detailsQuery.data

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [onClose])

  function reportOk(message: string) {
    setFeedbackIsError(false)
    setFeedback(message)
  }

  function reportError(error: unknown, fallback: string) {
    setFeedbackIsError(true)
    setFeedback(getApiErrorMessage(error, fallback))
  }

  async function handleAddToWatchlist() {
    setFeedback('')
    try {
      await addToWatchlist.mutateAsync(film)
      reportOk('Фильм добавлен в «Смотреть позже»')
    } catch (error) {
      reportError(error, 'Не удалось добавить фильм в список ожидания')
    }
  }

  async function handleAddToLibrary() {
    setFeedback('')
    if (status === 'watched' && !watchedAt) {
      reportError(
        new Error('Укажите дату просмотра.'),
        'Не удалось добавить фильм в библиотеку',
      )
      return
    }
    try {
      await addToLibrary.mutateAsync({
        film,
        status,
        watchedAt: status === 'watched' ? watchedAt : undefined,
      })
      const label =
        STATUS_OPTIONS.find((option) => option.value === status)?.label ??
        'Библиотека'
      reportOk(
        status === 'watched'
          ? 'Просмотр добавлен в дневник и библиотеку.'
          : `Фильм добавлен в библиотеку: ${label.toLowerCase()}`,
      )
    } catch (error) {
      reportError(error, 'Не удалось добавить фильм в библиотеку')
    }
  }

  const ratingKp =
    typeof film.rating_kp === 'number' ? film.rating_kp.toFixed(1) : null
  const ratingImdb =
    typeof film.rating_imdb === 'number' ? film.rating_imdb.toFixed(1) : null
  const busy = addToWatchlist.isPending || addToLibrary.isPending
  // The list payload is a summary; the detail payload carries the full text,
  // slogan, countries and ratings, so prefer it when it has arrived.
  const slogan = details?.slogan ?? film.slogan
  const description = details?.description ?? film.description
  const countries =
    film.countries.length > 0 ? film.countries : (details?.countries ?? [])
  const ageRating = film.age_rating ?? details?.age_rating ?? null
  const votes = film.votes_kp ?? details?.votes_kp ?? null
  const meta: string[] = [yearRange(film)]
  if (film.is_series) {
    meta.push(seriesSummary(film, details))
  } else if (film.runtime) {
    meta.push(`${film.runtime} мин`)
  }
  if (ageRating) meta.push(`${ageRating}+`)

  const facts: { label: string; value: string }[] = []
  if (details?.premiere_world) {
    facts.push({ label: 'Премьера в мире', value: formatDate(details.premiere_world) })
  }
  if (details?.premiere_russia) {
    facts.push({
      label: 'Премьера в России',
      value: formatDate(details.premiere_russia),
    })
  }
  if (details?.budget) facts.push({ label: 'Бюджет', value: details.budget })
  if (details?.fees_world) {
    facts.push({ label: 'Сборы в мире', value: details.fees_world })
  }
  if (countries.length > 0) {
    facts.push({ label: 'Страны', value: countries.join(', ') })
  }
  if (details?.rating_mpaa) {
    facts.push({ label: 'Рейтинг MPAA', value: details.rating_mpaa })
  }
  if (details?.top250) {
    facts.push({ label: 'Топ-250 Кинопоиска', value: `#${details.top250}` })
  }
  if (details?.awards_count) {
    facts.push({ label: 'Наград', value: String(details.awards_count) })
  }

  return (
    <div
      className="dialog-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <section
        aria-labelledby="film-dialog-title"
        aria-modal="true"
        className="film-dialog"
        role="dialog"
      >
        <button
          aria-label="Закрыть"
          className="dialog-close"
          onClick={onClose}
          type="button"
        >
          ×
        </button>

        <div className="film-dialog-layout">
          <div className="film-dialog-art">
            {film.poster_url && !imageFailed ? (
              <img
                alt={`Постер фильма «${film.title}»`}
                onError={() => setImageFailed(true)}
                src={film.poster_url}
              />
            ) : (
              <div className="poster-fallback" aria-label="Постер отсутствует">
                <span aria-hidden="true">C</span>
                <small>CINETRACK</small>
              </div>
            )}
          </div>

          <div className="film-dialog-body">
            <div className="film-dialog-kicker">
              <p className="search-kicker">
                {film.is_series ? 'СЕРИАЛ' : 'О ФИЛЬМЕ'}
              </p>
              {film.is_series && (
                <span className="series-chip">
                  {details?.seasons_count
                    ? `${details.seasons_count} ${plural(details.seasons_count, 'сезон', 'сезона', 'сезонов')}`
                    : 'сериал'}
                </span>
              )}
            </div>
            <h2 id="film-dialog-title">{film.title}</h2>
            {film.original_title && (
              <p className="film-dialog-original">{film.original_title}</p>
            )}
            {slogan && <p className="film-dialog-slogan">«{slogan}»</p>}

            <p className="film-dialog-meta">{meta.join(' · ')}</p>

            <div className="film-dialog-ratings">
              {ratingKp && (
                <span className="rating-pill">
                  КП <strong>{ratingKp}</strong>
                </span>
              )}
              {ratingImdb && (
                <span className="rating-pill">
                  IMDb <strong>{ratingImdb}</strong>
                </span>
              )}
              {votes ? (
                <span className="rating-votes">
                  {formatNumber(votes)} оценок
                </span>
              ) : null}
            </div>

            {film.genres.length > 0 && (
              <div className="genre-list film-dialog-genres">
                {film.genres.map((genre) => (
                  <span key={genre}>{genre}</span>
                ))}
              </div>
            )}

            <p className="film-dialog-description">
              {description ?? 'Описание для этого фильма пока недоступно.'}
            </p>

            {detailsQuery.isLoading && (
              <p className="film-dialog-loading">
                <span className="loading-mark" /> Уточняем данные о фильме…
              </p>
            )}
            {detailsQuery.isError && (
              <p className="film-dialog-note">
                Подробные сведения сейчас недоступны — показано основное.
              </p>
            )}

            {facts.length > 0 && (
              <dl className="film-dialog-facts">
                {facts.map((fact) => (
                  <div key={fact.label}>
                    <dt>{fact.label}</dt>
                    <dd>{fact.value}</dd>
                  </div>
                ))}
              </dl>
            )}

            {details && details.directors.length > 0 && (
              <p className="film-dialog-people">
                <span>Режиссёр</span>
                {details.directors.join(', ')}
              </p>
            )}
            {details && details.actors.length > 0 && (
              <p className="film-dialog-people">
                <span>В ролях</span>
                {details.actors.join(', ')}
              </p>
            )}
            {film.imdb_id && (
              <a
                className="film-dialog-imdb"
                href={`https://www.imdb.com/title/${film.imdb_id}/`}
                rel="noreferrer"
                target="_blank"
              >
                Страница на IMDb ↗
              </a>
            )}

            <div className="film-dialog-actions">
              <button
                className="add-to-diary-button"
                onClick={() => onAddToDiary(film)}
                type="button"
              >
                + Добавить в дневник
              </button>
              <button
                className="film-dialog-secondary"
                disabled={busy}
                onClick={() => void handleAddToWatchlist()}
                type="button"
              >
                {addToWatchlist.isPending ? 'Добавляем…' : 'Смотреть позже'}
              </button>
            </div>

            <div className="film-dialog-library">
              <label className="film-dialog-status">
                <span>В библиотеку со статусом</span>
                <select
                  disabled={busy}
                  onChange={(event) => setStatus(event.target.value as FilmStatus)}
                  value={status}
                >
                  {STATUS_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <button
                className="film-dialog-secondary"
                disabled={busy}
                onClick={() => void handleAddToLibrary()}
                type="button"
              >
                {addToLibrary.isPending ? 'Сохраняем…' : 'Добавить в библиотеку'}
              </button>
              {status === 'watched' && (
                <label className="film-dialog-status film-dialog-date">
                  <span>Дата просмотра</span>
                  <input
                    max={todayAsLocalDate()}
                    onChange={(event) => setWatchedAt(event.target.value)}
                    required
                    type="date"
                    value={watchedAt}
                  />
                </label>
              )}
            </div>

            {feedback && (
              <p
                className={
                  feedbackIsError
                    ? 'film-action-feedback error'
                    : 'film-action-feedback'
                }
                role={feedbackIsError ? 'alert' : 'status'}
              >
                {feedback}
              </p>
            )}
          </div>
        </div>
      </section>
    </div>
  )
}
