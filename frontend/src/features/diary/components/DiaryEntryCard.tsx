import type { DiaryEntry } from '../api'

type DiaryEntryCardProps = {
  entry: DiaryEntry
  isDeleting: boolean
  onEdit: (entry: DiaryEntry) => void
  onDelete: (entry: DiaryEntry) => void
}

function formatWatchedDate(value: string) {
  return new Intl.DateTimeFormat('ru-RU', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date(`${value}T00:00:00`))
}

export function DiaryEntryCard({
  entry,
  isDeleting,
  onEdit,
  onDelete,
}: DiaryEntryCardProps) {
  return (
    <article className="diary-entry">
      <div className="diary-entry-poster">
        {entry.film.poster_url ? (
          <img
            alt={`Постер фильма «${entry.film.title}»`}
            loading="lazy"
            src={entry.film.poster_url}
          />
        ) : (
          <span aria-label="Постер отсутствует">C</span>
        )}
      </div>
      <div className="diary-entry-content">
        <div className="diary-entry-topline">
          <div>
            <h3>{entry.film.title}</h3>
            <p className="film-year">
              {entry.film.year ?? 'Год неизвестен'}
              {' · '}
              {formatWatchedDate(entry.watched_at)}
              {entry.is_rewatch && <span className="rewatch-badge">ПЕРЕСМОТР</span>}
            </p>
          </div>
          {entry.rating != null && (
            <span className="entry-rating">{entry.rating}<small>/10</small></span>
          )}
        </div>
        {entry.review && <p className="entry-review">{entry.review}</p>}
        {entry.film.genres.length > 0 && (
          <div className="genre-list">
            {entry.film.genres.slice(0, 3).map((genre) => (
              <span key={genre}>{genre}</span>
            ))}
          </div>
        )}
        <div className="entry-actions">
          <button onClick={() => onEdit(entry)} type="button">Изменить</button>
          <button
            className="delete-entry-button"
            disabled={isDeleting}
            onClick={() => onDelete(entry)}
            type="button"
          >
            {isDeleting ? 'Удаляем…' : 'Удалить'}
          </button>
        </div>
      </div>
    </article>
  )
}
