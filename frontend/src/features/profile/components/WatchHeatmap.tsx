type WatchHeatmapProps = {
  entries: { date: string; count: number }[]
}

const TODAY = new Date()
TODAY.setHours(0, 0, 0, 0)

function dateKey(value: Date) {
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function intensity(count: number) {
  if (count === 0) return 'heat-cell level-0'
  if (count === 1) return 'heat-cell level-1'
  if (count === 2) return 'heat-cell level-2'
  if (count <= 4) return 'heat-cell level-3'
  return 'heat-cell level-4'
}

export function WatchHeatmap({ entries }: WatchHeatmapProps) {
  const today = new Date(TODAY)
  const rangeStart = new Date(today)
  rangeStart.setDate(rangeStart.getDate() - 364)
  const start = new Date(rangeStart)
  start.setDate(start.getDate() - start.getDay())
  const countByDate = new Map(entries.map(({ date, count }) => [date, count]))
  const weeks: { date: Date; count: number; inRange: boolean }[][] = []

  for (let week = 0; week < 53; week += 1) {
    const days = []
    for (let day = 0; day < 7; day += 1) {
      const date = new Date(start)
      date.setDate(start.getDate() + week * 7 + day)
      const key = dateKey(date)
      days.push({
        date,
        count: countByDate.get(key) ?? 0,
        inRange: date >= rangeStart && date <= today,
      })
    }
    weeks.push(days)
  }

  const monthLabels = weeks
    .map((week, index) => {
      const firstDay = week[0].date
      return firstDay.getDate() <= 7 && index % 4 === 0
        ? new Intl.DateTimeFormat('ru-RU', { month: 'short' }).format(firstDay)
        : ''
    })

  return (
    <section className="stats-card heatmap-card" aria-labelledby="heatmap-title">
      <div className="stats-card-heading">
        <div>
          <p className="search-kicker">РИТМ ПРОСМОТРОВ</p>
          <h3 id="heatmap-title">Активность за год</h3>
        </div>
        <span className="stats-caption">За последние 365 дней</span>
      </div>
      <div className="heatmap-scroll">
        <div
          className="heatmap"
          role="img"
          aria-label="Календарь активности просмотров за последние 365 дней"
        >
          <div className="heatmap-months" aria-hidden="true">
            {monthLabels.map((label, index) => (
              <span key={index}>{label}</span>
            ))}
          </div>
          <div className="heatmap-body">
            <div className="heatmap-weekdays" aria-hidden="true">
              <span>Вс</span>
              <span />
              <span>Вт</span>
              <span />
              <span>Чт</span>
              <span />
              <span>Сб</span>
            </div>
            {weeks.map((week, weekIndex) => (
              <div className="heatmap-week" key={weekIndex}>
                {week.map(({ date, count, inRange }) => (
                  <span
                    className={inRange ? intensity(count) : 'heat-cell outside-range'}
                    key={dateKey(date)}
                    title={
                      inRange
                        ? `${date.toLocaleDateString('ru-RU')}: ${count} ${count === 1 ? 'просмотр' : 'просмотров'}`
                        : undefined
                    }
                  />
                ))}
              </div>
            ))}
          </div>
        </div>
      </div>
      <div className="heatmap-legend" aria-hidden="true">
        <span>Меньше</span>
        {[0, 1, 2, 3, 4].map((level) => (
          <span className={`heat-cell level-${level}`} key={level} />
        ))}
        <span>Больше</span>
      </div>
    </section>
  )
}
