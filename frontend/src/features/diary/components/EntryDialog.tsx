import { useState, type FormEvent } from 'react'
import type { FilmSearchItem } from '../../films/api'
import type { DiaryEntry, EntryPayload, EntryUpdatePayload } from '../api'

type EntryDialogProps = {
  film?: FilmSearchItem
  entry?: DiaryEntry
  isSaving: boolean
  onClose: () => void
  onSave: (payload: EntryPayload | EntryUpdatePayload) => Promise<void>
}

function todayAsLocalDate() {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export function EntryDialog({
  film,
  entry,
  isSaving,
  onClose,
  onSave,
}: EntryDialogProps) {
  const [watchedAt, setWatchedAt] = useState(entry?.watched_at ?? todayAsLocalDate())
  const [rating, setRating] = useState(
    entry?.rating == null ? '' : String(entry.rating),
  )
  const [review, setReview] = useState(entry?.review ?? '')
  const [isRewatch, setIsRewatch] = useState(entry?.is_rewatch ?? false)
  const [error, setError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    const payload = {
      rating: rating ? Number(rating) : null,
      review: review.trim() || null,
      watched_at: watchedAt,
      is_rewatch: isRewatch,
    }

    try {
      await onSave(film ? { ...payload, film } : payload)
    } catch (saveError) {
      setError(
        saveError instanceof Error
          ? saveError.message
          : 'Не удалось сохранить запись. Попробуйте ещё раз.',
      )
    }
  }

  return (
    <div
      className="dialog-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !isSaving) onClose()
      }}
    >
      <section
        aria-labelledby="entry-dialog-title"
        aria-modal="true"
        className="entry-dialog"
        role="dialog"
      >
        <button
          aria-label="Закрыть"
          className="dialog-close"
          disabled={isSaving}
          onClick={onClose}
          type="button"
        >
          ×
        </button>
        <p className="search-kicker">{entry ? 'ИЗМЕНИТЬ ЗАПИСЬ' : 'НОВАЯ ЗАПИСЬ'}</p>
        <h2 id="entry-dialog-title">
          {entry ? 'Редактировать просмотр' : 'Добавить просмотр'}
        </h2>
        <p className="dialog-film-title">{entry?.film.title ?? film?.title}</p>

        <form className="entry-form" onSubmit={handleSubmit}>
          <label className="entry-field">
            <span>Дата просмотра</span>
            <input
              max={todayAsLocalDate()}
              onChange={(event) => setWatchedAt(event.target.value)}
              required
              type="date"
              value={watchedAt}
            />
          </label>

          <label className="entry-field">
            <span>Оценка</span>
            <select
              onChange={(event) => setRating(event.target.value)}
              value={rating}
            >
              <option value="">Без оценки</option>
              {Array.from({ length: 10 }, (_, index) => index + 1).map((value) => (
                <option key={value} value={value}>{value} / 10</option>
              ))}
            </select>
          </label>

          <label className="entry-field">
            <span>Впечатления</span>
            <textarea
              maxLength={10000}
              onChange={(event) => setReview(event.target.value)}
              placeholder="Что запомнилось?"
              rows={4}
              value={review}
            />
            <span className="field-counter">{review.length} / 10000</span>
          </label>

          <label className="rewatch-field">
            <input
              checked={isRewatch}
              onChange={(event) => setIsRewatch(event.target.checked)}
              type="checkbox"
            />
            <span>Пересмотр</span>
          </label>

          {error && <p className="form-error" role="alert">{error}</p>}

          <div className="dialog-actions">
            <button
              className="secondary-button"
              disabled={isSaving}
              onClick={onClose}
              type="button"
            >
              Отмена
            </button>
            <button className="search-button" disabled={isSaving} type="submit">
              {isSaving ? 'Сохраняем…' : 'Сохранить'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
