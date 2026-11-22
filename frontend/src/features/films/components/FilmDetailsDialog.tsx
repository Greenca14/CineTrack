import { useEffect, useState } from 'react'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import type { FilmStatus } from '../../library/api'
import {
  useAddToLibrary,
  useAddToWatchlist,
} from '../../library/hooks/useUserFilms'
import type { FilmSearchItem } from '../api'

const STATUS_OPTIONS: { value: FilmStatus; label: string }[] = [
  { value: 'planned', label: 'Хочу посмотреть' },
  { value: 'watching', label: 'Смотрю' },
  { value: 'watched', label: 'Просмотрено' },
  { value: 'on_hold', label: 'Отложено' },
  { value: 'dropped', label: 'Брошено' },
  { value: 'not_watched', label: 'Не смотрел' },
]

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
  const [feedback, setFeedback] = useState('')
  const [feedbackIsError, setFeedbackIsError] = useState(false)
  const [imageFailed, setImageFailed] = useState(false)
  const addToWatchlist = useAddToWatchlist()
  const addToLibrary = useAddToLibrary()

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
    try {
      await addToLibrary.mutateAsync({ film, status })
      const label =
        STATUS_OPTIONS.find((option) => option.value === status)?.label ??
        'Библиотека'
      reportOk(`Фильм добавлен в библиотеку: ${label.toLowerCase()}`)
    } catch (error) {
      reportError(error, 'Не удалось добавить фильм в библиотеку')
    }
  }

  const rating =
    typeof film.rating_kp === 'number' ? film.rating_kp.toFixed(1) : null
  const imdb =
    typeof film.rating_imdb === 'number' ? film.rating_imdb.toFixed(1) : null
  const busy = addToWatchlist.isPending || addToLibrary.isPending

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
            <p className="search-kicker">О ФИЛЬМЕ</p>
            <h2 id="film-dialog-title">{film.title}</h2>
            {film.original_title && (
              <p className="film-dialog-original">{film.original_title}</p>
            )}

            <p className="film-dialog-meta">
              {film.year ?? 'год неизвестен'}
              {film.runtime ? ` · ${film.runtime} мин` : ''}
              {rating ? ` · КП ${rating}` : ''}
              {imdb ? ` · IMDb ${imdb}` : ''}
            </p>

            {film.genres.length > 0 && (
              <div className="genre-list film-dialog-genres">
                {film.genres.map((genre) => (
                  <span key={genre}>{genre}</span>
                ))}
              </div>
            )}

            <p className="film-dialog-description">
              {film.description ?? 'Описание для этого фильма пока недоступно.'}
            </p>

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
