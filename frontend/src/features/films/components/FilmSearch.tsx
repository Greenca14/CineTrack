import { useState, type FormEvent } from 'react'
import { useDebounce } from '../../../shared/hooks/useDebounce'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { FilmPoster } from './FilmPoster'
import { useFilmCatalog, useFilmSearch } from '../hooks/useFilmSearch'
import type { FilmSearchItem } from '../api'

type FilmSearchProps = {
  onAddToDiary: (film: FilmSearchItem) => void
  onAddToWatchlist: (film: FilmSearchItem) => Promise<void>
}

export function FilmSearch({ onAddToDiary, onAddToWatchlist }: FilmSearchProps) {
  const [input, setInput] = useState('')
  const [page, setPage] = useState(1)
  const query = useDebounce(input.trim(), 350)
  const search = useFilmSearch(query, page)
  const hasQuery = input.trim().length > 0
  const catalog = useFilmCatalog(page, !hasQuery)
  const results = hasQuery ? search : catalog

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setPage(1)
  }

  function handlePageChange(nextPage: number) {
    setPage(nextPage)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const isDebouncing = hasQuery && input.trim() !== query

  return (
    <section className="film-search" aria-labelledby="film-search-title">
      <div className="search-heading">
        <div>
          <p className="search-kicker">КАТАЛОГ ФИЛЬМОВ</p>
          <h2 id="film-search-title">Что будем смотреть?</h2>
          <p className="search-description">
            Популярные фильмы из каталога PoiskKino или поиск по названию.
          </p>
        </div>
      </div>

      <form className="film-search-form" onSubmit={handleSubmit} role="search">
        <label className="search-input-wrap">
          <svg
            aria-hidden="true"
            className="search-icon"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle cx="10.8" cy="10.8" r="6.8" stroke="currentColor" strokeWidth="1.7" />
            <path d="m16 16 4.2 4.2" stroke="currentColor" strokeLinecap="round" strokeWidth="1.7" />
          </svg>
          <span className="sr-only">Название фильма</span>
          <input
            autoComplete="off"
            maxLength={200}
            onChange={(event) => {
              setInput(event.target.value)
              setPage(1)
            }}
            placeholder="Например, Интерстеллар"
            type="search"
            value={input}
          />
          {input && (
            <button
              aria-label="Очистить поисковый запрос"
              className="clear-search"
              onClick={() => {
                setInput('')
                setPage(1)
              }}
              type="button"
            >
              ×
            </button>
          )}
        </label>
        <button className="search-button" disabled={!input.trim()} type="submit">
          Найти
        </button>
      </form>

      <div className="search-results" aria-live="polite" aria-busy={results.isFetching || isDebouncing}>
        {(isDebouncing || results.isLoading) && (
          <div className="search-status">
            <span className="loading-mark" />
            <span>{hasQuery ? `Ищем «${input.trim()}»…` : 'Загружаем каталог…'}</span>
          </div>
        )}

        {results.isError && !isDebouncing && (
          <div className="search-message search-error" role="alert">
            <p>{getApiErrorMessage(results.error, 'Не удалось загрузить фильмы.')}</p>
            <button className="text-button" onClick={() => void results.refetch()} type="button">
              Повторить
            </button>
          </div>
        )}

        {results.isSuccess && !isDebouncing && (
          <>
            <div className="results-toolbar">
              <p>
                {hasQuery
                  ? <>Результаты для <strong>«{query}»</strong></>
                  : <strong>Популярные фильмы</strong>}
              </p>
              <span className="source-badge">
                {results.data.source === 'cache' ? 'ИЗ КЭША' : 'POISKKINO'}
              </span>
            </div>

            {results.data.results.length === 0 ? (
              <div className="search-message">
                <p>{hasQuery ? 'Ничего не найдено' : 'Каталог пуст'}</p>
                {hasQuery && <span>Попробуйте изменить название фильма.</span>}
              </div>
            ) : (
              <div className="film-grid">
                {results.data.results.map((film) => (
                  <FilmPoster
                    film={film}
                    key={film.kinopoisk_id}
                    onAddToDiary={onAddToDiary}
                    onAddToWatchlist={onAddToWatchlist}
                  />
                ))}
              </div>
            )}

            {results.data.total_pages > 1 && (
              <nav className="pagination" aria-label="Страницы результатов поиска">
                <button
                  className="page-button"
                  disabled={page <= 1 || results.isFetching}
                  onClick={() => handlePageChange(page - 1)}
                  type="button"
                >
                  Назад
                </button>
                <span>Страница {page} из {results.data.total_pages}</span>
                <button
                  className="page-button"
                  disabled={page >= results.data.total_pages || results.isFetching}
                  onClick={() => handlePageChange(page + 1)}
                  type="button"
                >
                  Далее
                </button>
              </nav>
            )}
          </>
        )}
      </div>
    </section>
  )
}
