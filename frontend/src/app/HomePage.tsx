import { lazy, Suspense, useCallback, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Diary } from '../features/diary/components/Diary'
import { EntryDialog } from '../features/diary/components/EntryDialog'
import {
  useCreateEntry,
} from '../features/diary/hooks/useEntries'
import { FilmSearch } from '../features/films/components/FilmSearch'
import { FilmDetailsDialog } from '../features/films/components/FilmDetailsDialog'
import { FilmDialogContext } from '../features/films/context/FilmDialogContext'
import type { FilmSearchItem } from '../features/films/api'
import type { EntryPayload } from '../features/diary/api'
import { UserFilmCollection } from '../features/library/components/UserFilmCollection'
import { Feed } from '../features/social/components/Feed'
import { getApiErrorMessage } from '../shared/lib/apiError'
import { useAuth } from '../features/auth/hooks/useAuth'

const Profile = lazy(() =>
  import('../features/profile/components/Profile').then(({ Profile }) => ({
    default: Profile,
  })),
)

export function HomePage() {
  const { username, logout } = useAuth()
  const navigate = useNavigate()
  const [activeSection, setActiveSection] = useState<
    'search' | 'diary' | 'watchlist' | 'library' | 'profile' | 'feed'
  >('search')
  const [profileUsername, setProfileUsername] = useState('')
  const [selectedFilm, setSelectedFilm] = useState<FilmSearchItem | null>(null)
  const [detailsFilm, setDetailsFilm] = useState<FilmSearchItem | null>(null)
  const [error, setError] = useState('')
  const createEntry = useCreateEntry()
  const openFilm = useCallback((film: FilmSearchItem) => {
    setDetailsFilm(film)
  }, [])

  async function handleLogout() {
    setError('')
    try {
      await logout()
      navigate('/login', { replace: true })
    } catch (logoutError) {
      setError(
        getApiErrorMessage(
          logoutError,
          'Не удалось завершить сессию на сервере. Попробуйте ещё раз.',
        ),
      )
    }
  }

  async function handleCreateEntry(payload: EntryPayload | Omit<EntryPayload, 'film'>) {
    if (!('film' in payload)) {
      throw new Error('Для новой записи нужно выбрать фильм.')
    }
    try {
      await createEntry.mutateAsync(payload)
      setSelectedFilm(null)
      setActiveSection('diary')
    } catch (createError) {
      throw new Error(
        getApiErrorMessage(createError, 'Не удалось добавить фильм в дневник.'),
      )
    }
  }

  return (
    <FilmDialogContext.Provider value={openFilm}>
      <main className="home-shell">
      <header className="home-header">
        <div className="brand" aria-label="CineTrack">
          <span className="brand-mark" aria-hidden="true">C</span>
          <span>cine<span className="brand-accent">track</span></span>
        </div>
        <button className="logout-button" onClick={handleLogout} type="button">
          Выйти
        </button>
      </header>
      <section className="home-content">
        <p className="app-kicker">ВАШЕ КИНОПРОСТРАНСТВО</p>
        <h1 className="home-title">
          Истории,
          <br />которые <span>остаются.</span>
        </h1>
        {username && (
          <p className="home-greeting">С возвращением, @{username}</p>
        )}
        <nav className="home-tabs" aria-label="Разделы CineTrack">
          <button
            aria-current={activeSection === 'search' ? 'page' : undefined}
            className={activeSection === 'search' ? 'home-tab active' : 'home-tab'}
            onClick={() => setActiveSection('search')}
            type="button"
          >
            Каталог фильмов
          </button>
          <button
            aria-current={activeSection === 'diary' ? 'page' : undefined}
            className={activeSection === 'diary' ? 'home-tab active' : 'home-tab'}
            onClick={() => setActiveSection('diary')}
            type="button"
          >
            Дневник
          </button>
          <button
            aria-current={activeSection === 'watchlist' ? 'page' : undefined}
            className={activeSection === 'watchlist' ? 'home-tab active' : 'home-tab'}
            onClick={() => setActiveSection('watchlist')}
            type="button"
          >
            Смотреть позже
          </button>
          <button
            aria-current={activeSection === 'library' ? 'page' : undefined}
            className={activeSection === 'library' ? 'home-tab active' : 'home-tab'}
            onClick={() => setActiveSection('library')}
            type="button"
          >
            Библиотека
          </button>
          <button
            aria-current={activeSection === 'profile' ? 'page' : undefined}
            className={activeSection === 'profile' ? 'home-tab active' : 'home-tab'}
            onClick={() => {
              setProfileUsername('')
              setActiveSection('profile')
            }}
            type="button"
          >
            Профиль
          </button>
          <button
            aria-current={activeSection === 'feed' ? 'page' : undefined}
            className={activeSection === 'feed' ? 'home-tab active' : 'home-tab'}
            onClick={() => setActiveSection('feed')}
            type="button"
          >
            Лента
          </button>
        </nav>
        {error && <p className="form-error" role="alert">{error}</p>}
        {activeSection === 'search' ? (
          <>
            <p className="app-description home-intro">
              Ищите фильмы в каталоге, чтобы начать собирать свою личную киноисторию.
            </p>
            <FilmSearch />
          </>
        ) : activeSection === 'diary' ? (
          <Diary />
        ) : activeSection === 'watchlist' ? (
          <UserFilmCollection type="watchlist" />
        ) : activeSection === 'profile' ? (
          <Suspense
            fallback={
              <div className="diary-state">
                <span className="loading-mark" />
                <span>Загружаем профиль…</span>
              </div>
            }
          >
            <Profile
              currentUsername={username ?? ''}
              initialUsername={profileUsername}
              key={profileUsername || username || 'self'}
            />
          </Suspense>
        ) : activeSection === 'feed' ? (
          <Feed
            onOpenProfile={(profile) => {
              setProfileUsername(profile)
              setActiveSection('profile')
            }}
          />
        ) : (
          <UserFilmCollection type="library" />
        )}
      </section>
      {detailsFilm && (
        <FilmDetailsDialog
          film={detailsFilm}
          onAddToDiary={(film) => {
            setDetailsFilm(null)
            setSelectedFilm(film)
          }}
          onClose={() => setDetailsFilm(null)}
        />
      )}
      {selectedFilm && (
        <EntryDialog
          film={selectedFilm}
          isSaving={createEntry.isPending}
          onClose={() => setSelectedFilm(null)}
          onSave={handleCreateEntry}
        />
      )}
      </main>
    </FilmDialogContext.Provider>
  )
}
