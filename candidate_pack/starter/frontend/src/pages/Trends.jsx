import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useTheme, useThemes, useTrends } from "../lib/queries";
import { Card, CardHeader, EmptyState, ErrorState, LoadingBlock, PageHeader } from "../components/ui";

export default function Trends() {
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [granularity, setGranularity] = useState("month");
  const [theme, setTheme] = useState("");
  const [subTheme, setSubTheme] = useState("");
  const themes = useThemes();
  const selectedThemeDetail = useTheme(theme);
  const params = { granularity };
  if (start) params.start = start;
  if (end) params.end = end;
  if (theme) params.theme = theme;
  if (subTheme) params.sub_theme = subTheme;
  const trends = useTrends(params);


  return (
    <div className="space-y-6">
      <PageHeader title="Trends" description="Compare review volume and sentiment across dataset date coverage." />
      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <label className="text-xs font-medium text-slate-600">Start
            <input type="date" value={start} onChange={(event) => setStart(event.target.value)} className="mt-1 h-9 w-full rounded-md border border-line px-3 text-sm" />
          </label>
          <label className="text-xs font-medium text-slate-600">End
            <input type="date" value={end} onChange={(event) => setEnd(event.target.value)} className="mt-1 h-9 w-full rounded-md border border-line px-3 text-sm" />
          </label>
          <label className="text-xs font-medium text-slate-600">Granularity
            <select value={granularity} onChange={(event) => setGranularity(event.target.value)} className="mt-1 h-9 w-full rounded-md border border-line bg-white px-3 text-sm">
              <option value="day">Day</option>
              <option value="week">Week</option>
              <option value="month">Month</option>
            </select>
          </label>
          <label className="text-xs font-medium text-slate-600">Theme
            <select value={theme} onChange={(event) => { setTheme(event.target.value); setSubTheme(""); }} className="mt-1 h-9 w-full rounded-md border border-line bg-white px-3 text-sm">
              <option value="">All themes</option>
              {(themes.data || []).map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
          <label className="text-xs font-medium text-slate-600">Sub-theme
            <select
              value={subTheme}
              onChange={(event) => setSubTheme(event.target.value)}
              disabled={!theme}
              className="mt-1 h-9 w-full rounded-md border border-line bg-white px-3 text-sm disabled:bg-slate-50"
            >
              <option value="">All sub-themes</option>
              {(selectedThemeDetail.data?.subthemes || []).map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </label>
        </div>
      </Card>

      {trends.isLoading ? <LoadingBlock rows={5} /> : trends.isError ? (
        <ErrorState error={trends.error.message} onRetry={trends.refetch} />
      ) : trends.data?.range?.start === null ? (
        <EmptyState title="No imported review data" description="Upload a CSV to begin trend analysis." />
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Metric label="Negative review change" value={signed(trends.data.comparison.negative_review_count_change)} unit="reviews vs previous period" tone="negative" />
            <Metric label="Negative rate change" value={`${signed(trends.data.comparison.negative_sentiment_rate_change_pp)} pp`} unit="percentage-point change" tone="negative" />
            <Metric label="Current period" value={trends.data.comparison.current.review_count} unit="review volume" />
            <Metric label="Previous period" value={trends.data.comparison.previous.review_count} unit="review volume" />
          </div>

          {trends.data.time_series.length === 0 ? (
            <EmptyState title="No reviews in this range" description="Try a wider date range or remove an active filter." />
          ) : (
            <div className="grid gap-5 xl:grid-cols-2">
              <ChartCard title="Review volume" description="Distinct reviews in each period">
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={trends.data.time_series} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
                    <CartesianGrid vertical={false} stroke="#eef0f3" />
                    <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#64748b" }} tickLine={false} axisLine={false} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748b" }} tickLine={false} axisLine={false} />
                    <Tooltip />
                    <Line type="monotone" dataKey="volume" name="Reviews" stroke="#5b5ce2" strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
                  </LineChart>
                </ResponsiveContainer>
              </ChartCard>
              <ChartCard title="Sentiment breakdown" description="Classification sentiment counts; mixed-theme reviews may contribute to more than one sentiment">
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={trends.data.time_series} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
                    <CartesianGrid vertical={false} stroke="#eef0f3" />
                    <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#64748b" }} tickLine={false} axisLine={false} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748b" }} tickLine={false} axisLine={false} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Bar dataKey="positive" name="Positive" stackId="sentiment" fill="#21a67a" />
                    <Bar dataKey="neutral" name="Neutral" stackId="sentiment" fill="#94a3b8" />
                    <Bar dataKey="negative" name="Negative" stackId="sentiment" fill="#dc6875" />
                  </BarChart>
                </ResponsiveContainer>
              </ChartCard>
            </div>
          )}

          {trends.data.theme_trends?.length > 0 && (
            <ChartCard title="Theme negative trends" description="Negative distinct-review count for each discovered theme">
              <ResponsiveContainer width="100%" height={320}>
                <LineChart data={mergeThemeSeries(trends.data.theme_trends)} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
                  <CartesianGrid vertical={false} stroke="#eef0f3" />
                  <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#64748b" }} tickLine={false} axisLine={false} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#64748b" }} tickLine={false} axisLine={false} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  {trends.data.theme_trends.map((item, index) => (
                    <Line key={item.theme} type="monotone" dataKey={item.theme} stroke={["#5b5ce2", "#dc6875", "#1687a7", "#21a67a", "#d88b45"][index % 5]} strokeWidth={2} dot={false} />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {trends.data.emerging_issues?.length > 0 && (
            <Card>
              <CardHeader title="Emerging issue signals" description="Descriptive signals, not statistically validated forecasts" />
              <div className="divide-y divide-line">
                {trends.data.emerging_issues.map((issue) => (
                  <div key={issue.theme} className="grid gap-2 px-5 py-4 sm:grid-cols-[180px_1fr]">
                    <div>
                      <p className="text-sm font-medium text-ink">{issue.theme}</p>
                      <p className="mt-1 text-xs font-medium text-amber-700">Potential emerging issue</p>
                    </div>
                    <p className="text-sm text-slate-600">
                      Negative reviews changed by {signed(issue.negative_count_change)}; negative rate changed by {signed(issue.negative_rate_change_pp)} pp.
                      <span className="block mt-1 text-xs text-slate-500">{issue.caution}</span>
                    </p>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
}

function Metric({ label, value, unit, tone }) {
  return (
    <Card className="p-5">
      <p className="text-xs font-medium uppercase tracking-[0.08em] text-slate-500">{label}</p>
      <p className={`mt-3 text-[26px] font-semibold tracking-[-0.03em] ${tone === "negative" ? "text-rose-700" : "text-ink"}`}>{value}</p>
      <p className="mt-1 text-xs text-slate-500">{unit}</p>
    </Card>
  );
}

function ChartCard({ title, description, children }) {
  return (
    <Card>
      <CardHeader title={title} description={description} />
      <div className="p-4">{children}</div>
    </Card>
  );
}

function signed(value) {
  const number = Number(value || 0);
  return `${number > 0 ? "+" : ""}${Number.isInteger(number) ? number : number.toFixed(2)}`;
}

function mergeThemeSeries(themeTrends) {
  const result = {};
  for (const theme of themeTrends) {
    for (const point of theme.series) {
      result[point.period] ||= { period: point.period };
      result[point.period][theme.theme] = point.negative;
    }
  }
  return Object.values(result).sort((a, b) => a.period.localeCompare(b.period));
}
