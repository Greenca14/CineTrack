export function HomePage() {
  return (
    <main className="app-shell">
      <section className="app-card">
        <div className="brand" aria-label="CineTrack">
          <span className="brand-mark" aria-hidden="true">C</span>
          <span>cine<span className="brand-accent">track</span></span>
        </div>
        <p className="app-kicker">ЛИЧНЫЙ КИНО-ДНЕВНИК</p>
        <h1>Истории,<br />которые <span>остаются.</span></h1>
        <p className="app-description">
          CineTrack — пространство для просмотренных фильмов, заметок и
          кинооткрытий. Фронтенд инициализирован; дальше подключим API.
        </p>
        <div className="app-stage">
          <span className="app-stage-dot" />
          ЭТАП 01 · ИНИЦИАЛИЗАЦИЯ ФРОНТЕНДА
        </div>
      </section>
    </main>
  )
}
