import { createContext, useContext } from 'react'
import type { FilmSearchItem } from '../api'

export type OpenFilmHandler = (film: FilmSearchItem) => void

export const FilmDialogContext = createContext<OpenFilmHandler | null>(null)

/**
 * Lets any card (catalog, diary, library, feed) open the shared film dialog.
 */
export function useOpenFilm(): OpenFilmHandler {
  return useContext(FilmDialogContext) ?? (() => {})
}
