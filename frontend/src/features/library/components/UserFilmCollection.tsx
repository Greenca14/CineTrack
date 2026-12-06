import { useState } from 'react'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { todayAsLocalDate } from '../../../shared/lib/date'
import { useOpenFilm } from '../../films/context/FilmDialogContext'
import {
  useLibrary,
  useRemoveLibraryItem,
  useUpdateLibraryItem,
  useWatchlist,
} from '../hooks/useUserFilms'
import type { FilmStatus, LibrarySort, UserFilm } from '../api'

type UserFilmCollectionProps = {
  type: 'library' | 'watchlist'
}

const pageSize = 12

const statuses: { value: FilmStatus; label: string }[] = [
  { value: 'not_watched', label: 'Не просмотрен' },
  { value: 'planned', label: 'В планах' },
  { value: 'watching', label: 'Смотрю' },
  { value: 'watched', label: 'Просмотрен' },
  { value: 'on_hold', label: 'Отложен' },
  { value: 'dropped', label: 'Брошен' },
]

const statusLabels = new Map(statuses.map(({ value, label }) => [value, label]))
const validStatuses = new Set<string>(statuses.map(({ value }) => value))

function isFilmStatus(value: string): value is FilmStatus {
  return validStatuses.has(value)
}

function UserFilmCard({
  item,
  type,
  isUpdating,
  isRemoving,
  onStatusChange,
  onFavoriteToggle,
  onRemove,
}: {
  item: UserFilm
  type: UserFilmCollectionProps['type']
  isUpdating: boolean
  isRemoving: boolean
  onStatusChange: (item: UserFilm, status: FilmStatus) => void
  onFavoriteToggle: (item: UserFilm) => void
  onRemove: (item: UserFilm) => void
}) {
  const [imageFailed, setImageFailed] = useState(false)
  const openFilm = useOpenFilm()
  const showPoster = Boolean(item.film.poster_url && !imageFailed)

  return (
    <article className="collection-card">
      <div className="collection-poster">
        <button
          aria-label={`Подробнее о фильме «${item.film.title}»`}
          className="poster-open"
          onClick={() => openFilm(item.film)}
          type="button"
        >
          {showPoster ? (
            <img
              alt={`Постер фильма «${item.film.title}»`}
              loading="lazy"
              onError={() => setImageFailed(true)}
              src={item.film.poster_url ?? undefined}
            />
          ) : (
            <span aria-label="Постер отсутствует">C</span>
          )}
        </button>
        {item.film.is_series && <span className="series-badge">СЕРИАЛ</span>}
        {item.film.rating_kp != null && (
          <span className="collection-rating">
            ★ {item.film.rating_kp.toFixed(1)}
          </span>
        )}
      </div>
      <div className="collection-info">
        <h3 title={item.film.title}>
          <button
            className="film-title-button"
            onClick={() => openFilm(item.film)}
            type="button"
          >
            {item.film.title}
          </button>
        </h3>
        <p className="film-year">
          {item.film.year ?? 'Год неизвестен'}
          {item.film.is_series ? ' · сериал' : ''}
        </p>
        {item.film.genres.length > 0 && (
          <div className="genre-list">
            {item.film.genres.slice(0, 2).map((genre) => (
              <span key={genre}>{genre}</span>
            ))}
          </div>
        )}
        {type === 'library' ? (
          <div className="collection-actions">
            <label className="status-select-label">
              <span className="sr-only">Статус фильма</span>
              <select
                disabled={isUpdating}
                onChange={(event) => {
                  const status = event.target.value
                  if (isFilmStatus(status)) onStatusChange(item, status)
                }}
                value={item.status}
              >
                {statuses.map(({ value, label }) => (
                  <option key={value} value={value}>{label}</option>
                ))}
              </select>
            </label>
            <button
              aria-label={item.is_favorite ? 'Убрать из избранного' : 'Добавить в избранное'}
              aria-pressed={item.is_favorite}
              className={item.is_favorite ? 'favorite-button active' : 'favorite-button'}
              disabled={isUpdating}
              onClick={() => onFavoriteToggle(item)}
              type="button"
            >
              {item.is_favorite ? '★ В избранном' : '☆ В избранное'}
            </button>
          </div>
        ) : (
          <span className="watchlist-status">
            {statusLabels.get(item.status) ?? 'В планах'}
          </span>
        )}
        <button
          className="collection-remove"
          disabled={isRemoving}
          onClick={() => onRemove(item)}
          type="button"
        >
          {isRemoving ? 'Удаляем…' : 'Убрать из списка'}
        </button>
      </div>
    </article>
  )
}

export function UserFilmCollection({ type }: UserFilmCollectionProps) {
  const [page, setPage] = useState(0)
  const [statusFilter, setStatusFilter] = useState<FilmStatus | 'all'>('all')
  const [sortBy, setSortBy] = useState<LibrarySort>('recent')
  const [feedback, setFeedback] = useState('')
  const [watchedItem, setWatchedItem] = useState<UserFilm | null>(null)
  const [watchedAt, setWatchedAt] = useState(todayAsLocalDate())
  const [watchedError, setWatchedError] = useState('')
  const libraryQuery = useLibrary({
    limit: pageSize,
    offset: page * pageSize,
    status: statusFilter === 'all' ? undefined : statusFilter,
    sort_by: sortBy,
  })
  const watchlistQuery = useWatchlist({
    limit: pageSize,
    offset: page * pageSize,
  })
  const query = type === 'library' ? libraryQuery : watchlistQuery
  const updateMutation = useUpdateLibraryItem()
  const removeMutation = useRemoveLibraryItem()
  const title = type === 'library' ? 'Моя библиотека' : 'Список ожидания'

  async function updateItem(
    item: UserFilm,
    payload: { status?: FilmStatus; is_favorite?: boolean },
  ) {
    setFeedback('')
    try {
      await updateMutation.mutateAsync({ userFilmId: item.id, payload })
    } catch (error) {
      setFeedback(getApiErrorMessage(error, 'Не удалось обновить фильм.'))
    }
  }

  async function removeItem(item: UserFilm) {
    if (!window.confirm(`Убрать «${item.film.title}» из списка?`)) return
    setFeedback('')
    try {
      await removeMutation.mutateAsync(item.id)
      setFeedback('Фильм удалён из списка.')
    } catch (error) {
      setFeedback(getApiErrorMessage(error, 'Не удалось удалить фильм.'))
    }
  }

  function changeStatus(item: UserFilm, status: FilmStatus) {
    if (status === 'watched') {
      setWatchedItem(item)
      setWatchedAt(todayAsLocalDate())
      setWatchedError('')
      setFeedback('')
      return
    }
    void updateItem(item, { status })
  }

  async function saveWatchedDate() {
    if (!watchedItem) return
    setWatchedError('')
    try {
      await updateMutation.mutateAsync({
        userFilmId: watchedItem.id,
        payload: { status: 'watched', watched_at: watchedAt },
      })
      setWatchedItem(null)
      setFeedback('Просмотр добавлен в дневник.')
    } catch (error) {
      setWatchedError(
        getApiErrorMessage(error, 'Не удалось добавить просмотр в дневник.'),
      )
    }
  }

  return (
    <section className="collection-section" aria-labelledby="collection-title">
      <div className="collection-heading">
        <div>
          <p className="search-kicker">
            {type === 'library' ? 'ВАША КОЛЛЕКЦИЯ' : 'СОХРАНЁННЫЕ ФИЛЬМЫ'}
          </p>
          <h2 id="collection-title">{title}</h2>
          <p className="search-description">
            {type === 'library'
              ? 'Управляйте статусами и отмечайте любимое кино.'
              : 'Фильмы, которые вы хотите посмотреть.'}
          </p>
        </div>
        {query.data && <span className="diary-total">{query.data.total} фильмов</span>}
      </div>

      {type === 'library' && (
        <div className="library-toolbar" aria-label="Фильтры библиотеки">
          <label className="library-control">
            <span>Статус</span>
            <select
              onChange={(event) => {
                const value = event.target.value
                if (value === 'all') setStatusFilter('all')
                else if (isFilmStatus(value)) setStatusFilter(value)
                setPage(0)
              }}
              value={statusFilter}
            >
              <option value="all">Все статусы</option>
              {statuses.map(({ value, label }) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </label>
          <label className="library-control">
            <span>Сортировка</span>
            <select
              onChange={(event) => {
                const value = event.target.value
                if (value === 'recent' || value === 'title' || value === 'status') {
                  setSortBy(value)
                  setPage(0)
                }
              }}
              value={sortBy}
            >
              <option value="recent">Недавно обновлённые</option>
              <option value="title">По названию</option>
              <option value="status">По статусу</option>
            </select>
          </label>
        </div>
      )}

      {feedback && (
        <p className={feedback.startsWith('Фильм удалён') ? 'diary-feedback' : 'form-error'} role="status">
          {feedback}
        </p>
      )}

      {query.isLoading && (
        <div className="diary-state">
          <span className="loading-mark" />
          <span>Загружаем список…</span>
        </div>
      )}

      {query.isError && (
        <div className="diary-state diary-error" role="alert">
          <p>{getApiErrorMessage(query.error, 'Не удалось загрузить список.')}</p>
          <button className="text-button" onClick={() => void query.refetch()} type="button">
            Повторить
          </button>
        </div>
      )}

      {query.isSuccess && query.data.results.length === 0 && (
        <div className="diary-state">
          <span className="placeholder-mark" aria-hidden="true">C</span>
          <p>
            {type === 'watchlist'
              ? 'Список ожидания пуст'
              : statusFilter === 'all'
                ? 'Библиотека пока пуста'
                : 'Фильмов с таким статусом нет'}
          </p>
          <span>Найдите фильм и добавьте его в свою коллекцию.</span>
        </div>
      )}

      {query.isSuccess && query.data.results.length > 0 && (
        <>
          <div className="collection-grid" aria-busy={query.isFetching}>
            {query.data.results.map((item) => (
              <UserFilmCard
                isRemoving={removeMutation.isPending && removeMutation.variables === item.id}
                isUpdating={updateMutation.isPending && updateMutation.variables.userFilmId === item.id}
                item={item}
                key={item.id}
                onFavoriteToggle={(film) =>
                  void updateItem(film, { is_favorite: !film.is_favorite })
                }
                onRemove={(film) => void removeItem(film)}
                onStatusChange={changeStatus}
                type={type}
              />
            ))}
          </div>
          <nav className="pagination" aria-label={`${title}: страницы`}>
            <button
              className="page-button"
              disabled={page === 0 || query.isFetching}
              onClick={() => setPage((current) => Math.max(0, current - 1))}
              type="button"
            >
              Назад
            </button>
            <span>
              {page + 1} / {Math.max(1, Math.ceil(query.data.total / pageSize))}
            </span>
            <button
              className="page-button"
              disabled={
                query.isFetching ||
                (page + 1) * pageSize >= query.data.total
              }
              onClick={() => setPage((current) => current + 1)}
              type="button"
            >
              Далее
            </button>
          </nav>
        </>
      )}
      {watchedItem && (
        <div
          className="dialog-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !updateMutation.isPending) {
              setWatchedItem(null)
            }
          }}
        >
          <section
            aria-labelledby="watched-date-title"
            aria-modal="true"
            className="entry-dialog"
            role="dialog"
          >
            <button
              aria-label="Закрыть"
              className="dialog-close"
              disabled={updateMutation.isPending}
              onClick={() => setWatchedItem(null)}
              type="button"
            >
              ×
            </button>
            <p className="search-kicker">НОВАЯ ЗАПИСЬ</p>
            <h2 id="watched-date-title">Добавить просмотр</h2>
            <p className="dialog-film-title">{watchedItem.film.title}</p>
            <form
              className="entry-form"
              onSubmit={(event) => {
                event.preventDefault()
                void saveWatchedDate()
              }}
            >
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
              {watchedError && (
                <p className="form-error" role="alert">{watchedError}</p>
              )}
              <div className="dialog-actions">
                <button
                  className="secondary-button"
                  disabled={updateMutation.isPending}
                  onClick={() => setWatchedItem(null)}
                  type="button"
                >
                  Отмена
                </button>
                <button
                  className="search-button"
                  disabled={updateMutation.isPending}
                  type="submit"
                >
                  {updateMutation.isPending ? 'Сохраняем…' : 'Сохранить'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </section>
  )
}
