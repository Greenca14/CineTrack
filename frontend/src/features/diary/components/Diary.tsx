import { useMemo, useState } from 'react'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { useCreateEntry, useDeleteEntry, useEntries, useUpdateEntry } from '../hooks/useEntries'
import type { DiaryEntry, EntryPayload, EntryUpdatePayload } from '../api'
import { DiaryEntryCard } from './DiaryEntryCard'
import { EntryDialog } from './EntryDialog'

const PAGE_SIZE = 12

function getErrorMessage(error: unknown, fallback: string) {
  return getApiErrorMessage(error, fallback)
}

export function Diary() {
  const [page, setPage] = useState(0)
  const [watchedFrom, setWatchedFrom] = useState('')
  const [watchedTo, setWatchedTo] = useState('')
  const [selectedEntry, setSelectedEntry] = useState<DiaryEntry | null>(null)
  const [feedback, setFeedback] = useState('')
  const filters = useMemo(
    () => ({
      watched_from: watchedFrom || undefined,
      watched_to: watchedTo || undefined,
      limit: PAGE_SIZE,
      offset: page * PAGE_SIZE,
    }),
    [watchedFrom, watchedTo, page],
  )
  const entries = useEntries(filters)
  const createMutation = useCreateEntry()
  const updateMutation = useUpdateEntry()
  const deleteMutation = useDeleteEntry()

  async function saveEntry(payload: EntryPayload | EntryUpdatePayload) {
    setFeedback('')
    try {
      if (selectedEntry) {
        const updatePayload: EntryUpdatePayload = {
          rating: payload.rating,
          review: payload.review,
          watched_at: payload.watched_at,
          is_rewatch: payload.is_rewatch,
        }
        await updateMutation.mutateAsync({
          entryId: selectedEntry.id,
          payload: updatePayload,
        })
        setFeedback('Запись обновлена.')
      } else {
        if (!('film' in payload)) {
          throw new Error('Для новой записи нужно выбрать фильм.')
        }
        await createMutation.mutateAsync(payload)
        setPage(0)
        setFeedback('Фильм добавлен в дневник.')
      }
      setSelectedEntry(null)
    } catch (error) {
      throw new Error(
        getErrorMessage(error, 'Не удалось сохранить запись. Попробуйте ещё раз.'),
      )
    }
  }

  async function removeEntry(entry: DiaryEntry) {
    if (!window.confirm(`Удалить запись о фильме «${entry.film.title}»?`)) {
      return
    }
    setFeedback('')
    try {
      await deleteMutation.mutateAsync(entry.id)
      setFeedback('Запись удалена.')
    } catch (error) {
      setFeedback(getErrorMessage(error, 'Не удалось удалить запись.'))
    }
  }

  function changeDateFilter(
    setter: (value: string) => void,
    value: string,
  ) {
    setter(value)
    setPage(0)
    setFeedback('')
  }

  return (
    <section className="diary" aria-labelledby="diary-title">
      <div className="diary-heading">
        <div>
          <p className="search-kicker">ВАШИ ПРОСМОТРЫ</p>
          <h2 id="diary-title">Дневник</h2>
          <p className="search-description">Фильмы и впечатления, которые хочется сохранить.</p>
        </div>
        <span className="diary-total">
          {entries.data ? `${entries.data.total} записей` : ' '}
        </span>
      </div>

      <div className="diary-filters">
        <label>
          <span>С</span>
          <input
            aria-label="Дата просмотра с"
            max={watchedTo || undefined}
            onChange={(event) => changeDateFilter(setWatchedFrom, event.target.value)}
            type="date"
            value={watchedFrom}
          />
        </label>
        <label>
          <span>По</span>
          <input
            aria-label="Дата просмотра по"
            min={watchedFrom || undefined}
            onChange={(event) => changeDateFilter(setWatchedTo, event.target.value)}
            type="date"
            value={watchedTo}
          />
        </label>
        {(watchedFrom || watchedTo) && (
          <button
            className="clear-filters"
            onClick={() => {
              setWatchedFrom('')
              setWatchedTo('')
              setPage(0)
            }}
            type="button"
          >
            Сбросить даты
          </button>
        )}
      </div>

      {feedback && <p className="diary-feedback" role="status">{feedback}</p>}

      {entries.isLoading && (
        <div className="diary-state">
          <span className="loading-mark" />
          <span>Загружаем дневник…</span>
        </div>
      )}

      {entries.isError && (
        <div className="diary-state diary-error" role="alert">
          <p>{getErrorMessage(entries.error, 'Не удалось загрузить дневник.')}</p>
          <button className="text-button" onClick={() => void entries.refetch()} type="button">
            Повторить
          </button>
        </div>
      )}

      {entries.isSuccess && entries.data.results.length === 0 && (
        <div className="diary-state">
          <span className="placeholder-mark" aria-hidden="true">C</span>
          <p>{watchedFrom || watchedTo ? 'За этот период записей нет' : 'Ваш дневник пока пуст'}</p>
          <span>Найдите фильм и добавьте его в дневник просмотра.</span>
        </div>
      )}

      {entries.isSuccess && entries.data.results.length > 0 && (
        <>
          <div className="diary-list" aria-busy={entries.isFetching}>
            {entries.data.results.map((entry) => (
              <DiaryEntryCard
                entry={entry}
                isDeleting={deleteMutation.isPending && deleteMutation.variables === entry.id}
                key={entry.id}
                onDelete={(item) => void removeEntry(item)}
                onEdit={(item) => setSelectedEntry(item)}
              />
            ))}
          </div>
          <nav className="pagination" aria-label="Страницы дневника">
            <button
              className="page-button"
              disabled={page === 0 || entries.isFetching}
              onClick={() => setPage((current) => Math.max(0, current - 1))}
              type="button"
            >
              Назад
            </button>
            <span>
              {page + 1} / {Math.max(1, Math.ceil(entries.data.total / PAGE_SIZE))}
            </span>
            <button
              className="page-button"
              disabled={
                entries.isFetching ||
                (page + 1) * PAGE_SIZE >= entries.data.total
              }
              onClick={() => setPage((current) => current + 1)}
              type="button"
            >
              Далее
            </button>
          </nav>
        </>
      )}

      {selectedEntry && (
        <EntryDialog
          entry={selectedEntry}
          isSaving={updateMutation.isPending}
          onClose={() => setSelectedEntry(null)}
          onSave={saveEntry}
        />
      )}
    </section>
  )
}
