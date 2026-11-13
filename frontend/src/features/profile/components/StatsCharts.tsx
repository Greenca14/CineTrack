import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { UserStats } from '../api'

const chartMargin = { top: 8, right: 8, left: -18, bottom: 0 }

function formatMonth(month: string) {
  const [year, monthNumber] = month.split('-').map(Number)
  return new Intl.DateTimeFormat('ru-RU', { month: 'short' }).format(
    new Date(year, monthNumber - 1, 1),
  )
}

export function StatsCharts({ stats }: { stats: UserStats }) {
  const ratings = Object.entries(stats.rating_distribution)
    .map(([rating, count]) => ({ rating, count }))
    .sort((left, right) => Number(left.rating) - Number(right.rating))
  const monthly = stats.monthly.map((item) => ({
    ...item,
    label: formatMonth(item.month),
  }))

  return (
    <div className="charts-grid">
      <section className="stats-card chart-card" aria-labelledby="monthly-chart-title">
        <div className="stats-card-heading">
          <div>
            <p className="search-kicker">ПО МЕСЯЦАМ</p>
            <h3 id="monthly-chart-title">История просмотров</h3>
          </div>
        </div>
        {monthly.length > 0 ? (
          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthly} margin={chartMargin}>
                <CartesianGrid stroke="rgba(235,237,224,0.08)" vertical={false} />
                <XAxis
                  axisLine={false}
                  dataKey="label"
                  minTickGap={18}
                  tick={{ fill: '#92948b', fontSize: 10 }}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  axisLine={false}
                  tick={{ fill: '#777a70', fontSize: 9 }}
                  tickLine={false}
                  width={28}
                />
                <Tooltip
                  contentStyle={{
                    border: '1px solid rgba(235,237,224,0.14)',
                    borderRadius: 7,
                    color: '#f3f0e9',
                    background: '#171916',
                    fontSize: 11,
                  }}
                  cursor={{ fill: 'rgba(211,243,107,0.06)' }}
                  formatter={(value) => [`${value ?? 0}`, 'Просмотры']}
                  labelFormatter={(_, payload) =>
                    payload?.[0]?.payload?.month
                      ? formatFullMonth(payload[0].payload.month)
                      : ''
                  }
                />
                <Bar
                  dataKey="count"
                  fill="#d3f36b"
                  maxBarSize={28}
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="chart-empty">Пока недостаточно данных для графика.</div>
        )}
      </section>

      <section className="stats-card chart-card" aria-labelledby="rating-chart-title">
        <div className="stats-card-heading">
          <div>
            <p className="search-kicker">ВАШИ ОЦЕНКИ</p>
            <h3 id="rating-chart-title">Распределение рейтингов</h3>
          </div>
        </div>
        <div className="chart-container">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={ratings} margin={chartMargin}>
              <CartesianGrid stroke="rgba(235,237,224,0.08)" vertical={false} />
              <XAxis
                axisLine={false}
                dataKey="rating"
                tick={{ fill: '#92948b', fontSize: 10 }}
                tickLine={false}
              />
              <YAxis
                allowDecimals={false}
                axisLine={false}
                tick={{ fill: '#777a70', fontSize: 9 }}
                tickLine={false}
                width={28}
              />
              <Tooltip
                contentStyle={{
                  border: '1px solid rgba(235,237,224,0.14)',
                  borderRadius: 7,
                  color: '#f3f0e9',
                  background: '#171916',
                  fontSize: 11,
                }}
                cursor={{ fill: 'rgba(211,243,107,0.06)' }}
                formatter={(value) => [`${value ?? 0}`, 'Фильмы']}
                labelFormatter={(label) => `Оценка ${label}/10`}
              />
              <Bar
                dataKey="count"
                fill="#d3f36b"
                maxBarSize={24}
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>
    </div>
  )
}

function formatFullMonth(month: string) {
  const [year, monthNumber] = month.split('-').map(Number)
  return new Intl.DateTimeFormat('ru-RU', {
    month: 'long',
    year: 'numeric',
  }).format(new Date(year, monthNumber - 1, 1))
}
