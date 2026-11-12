import { useState, type FormEvent } from 'react'
import { useDebounce } from '../../../shared/hooks/useDebounce'
import { getApiErrorMessage } from '../../../shared/lib/apiError'
import { FilmPoster } from './FilmPoster'
import { useFilmSearch } from '../hooks/useFilmSearch'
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

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setPage(1)
  }

  function handlePageChange(nextPage: number) {
    setPage(nextPage)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const hasQuery = input.trim().length > 0
  const isDebouncing = input.trim() !== query

  return (
    <section className="film-search" aria-labelledby="film-search-title">
      <div className="search-heading">
        <div>
          <p className="search-kicker">КАТАЛОГ ФИЛЬМОВ</p>
          <h2 id="film-search-title">Что будем смотреть?</h2>
          <p className="search-description">
            Найдите фильм и узнайте о нём немного больше.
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

      <div className="search-results" aria-live="polite" aria-busy={search.isFetching || isDebouncing}>
        {!hasQuery && (
          <div className="search-placeholder">
            <span className="placeholder-mark" aria-hidden="true">C</span>
            <p>Введите название, чтобы найти фильм</p>
            <span>Ищем в каталоге PoiskKino</span>
          </div>
        )}

        {(isDebouncing || search.isLoading) && hasQuery && (
          <div className="search-status">
            <span className="loading-mark" />
            <span>Ищем «{input.trim()}»…</span>
          </div>
        )}

        {search.isError && !isDebouncing && (
          <div className="search-message search-error" role="alert">
            <p>{getApiErrorMessage(search.error, 'Не удалось выполнить поиск фильмов.')}</p>
            <button className="text-button" onClick={() => void search.refetch()} type="button">
              Повторить поиск
            </button>
          </div>
        )}

        {search.isSuccess && !isDebouncing && (
          <>
            <div className="results-toolbar">
              <p>
                Результаты для <strong>«{query}»</strong>
              </p>
              <span className="source-badge">
                {search.data.source === 'cache' ? 'ИЗ КЭША' : 'POISKKINO'}
              </span>
            </div>

            {search.data.results.length === 0 ? (
              <div className="search-message">
                <p>Ничего не найдено</p>
                <span>Попробуйте изменить название фильма.</span>
              </div>
            ) : (
              <div className="film-grid">
                {search.data.results.map((film) => (
                  <FilmPoster
                    film={film}
                    key={film.kinopoisk_id}
                    onAddToDiary={onAddToDiary}
                    onAddToWatchlist={onAddToWatchlist}
                  />
                ))}
              </div>
            )}

            {search.data.total_pages > 1 && (
              <nav className="pagination" aria-label="Страницы результатов поиска">
                <button
                  className="page-button"
                  disabled={page <= 1 || search.isFetching}
                  onClick={() => handlePageChange(page - 1)}
                  type="button"
                >
                  Назад
                </button>
                <span>Страница {page} из {search.data.total_pages}</span>
                <button
                  className="page-button"
                  disabled={page >= search.data.total_pages || search.isFetching}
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
