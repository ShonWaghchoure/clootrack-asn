import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Search } from "lucide-react";
import { useReviews, useTheme, useThemes } from "../lib/queries";
import { Card, EmptyState, ErrorState, LoadingBlock, PageHeader, StatusBadge } from "../components/ui";

export default function Reviews() {
  const [searchParams] = useSearchParams();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [theme, setTheme] = useState("");
  const [subTheme, setSubTheme] = useState("");
  const [sentiment, setSentiment] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const themes = useThemes();
  const themeDetail = useTheme(theme);

  useEffect(() => {
    const initialTheme = searchParams.get("theme");
    const initialSubTheme = searchParams.get("sub_theme");
    if (initialTheme) setTheme(initialTheme);
    if (initialSubTheme) setSubTheme(initialSubTheme);
  }, []);

  const params = { page, page_size: 20 };
  if (search) params.search = search;
  if (theme) params.theme = theme;
  if (subTheme) params.sub_theme = subTheme;
  if (sentiment) params.sentiment = sentiment;
  if (dateFrom) params.date_from = dateFrom;
  if (dateTo) params.date_to = dateTo;
  const reviews = useReviews(params);

  const resetPage = () => setPage(1);

  return (
    <div className="space-y-6">
      <PageHeader title="Reviews" description="Search and inspect classified source material." />
      <Card className="p-4">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-6">
          <label className="relative md:col-span-2 xl:col-span-2">
            <span className="sr-only">Search reviews</span>
            <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input value={search} onChange={(event) => { setSearch(event.target.value); resetPage(); }} placeholder="Search review text or ID" className="h-9 w-full rounded-md border border-line pl-9 pr-3 text-sm outline-none focus:border-accent" />
          </label>
          <label>
            <span className="sr-only">Theme</span>
            <select value={theme} onChange={(event) => { setTheme(event.target.value); setSubTheme(""); resetPage(); }} className="h-9 w-full rounded-md border border-line bg-white px-3 text-sm">
              <option value="">All themes</option>
              {(themes.data || []).map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </select>
          </label>
          <label>
            <span className="sr-only">Sub-theme</span>
            <select
              value={subTheme}
              onChange={(event) => { setSubTheme(event.target.value); resetPage(); }}
              disabled={!theme}
              className="h-9 w-full rounded-md border border-line bg-white px-3 text-sm disabled:bg-slate-50"
            >
              <option value="">All sub-themes</option>
              {(themeDetail.data?.subthemes || []).map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </label>
          <label>
            <span className="sr-only">Sentiment</span>
            <select value={sentiment} onChange={(event) => { setSentiment(event.target.value); resetPage(); }} className="h-9 w-full rounded-md border border-line bg-white px-3 text-sm">
              <option value="">All sentiment</option>
              <option value="positive">Positive</option>
              <option value="negative">Negative</option>
              <option value="neutral">Neutral</option>
            </select>
          </label>
          <div className="grid grid-cols-2 gap-2">
            <input aria-label="Start date" type="date" value={dateFrom} onChange={(event) => { setDateFrom(event.target.value); resetPage(); }} className="h-9 min-w-0 rounded-md border border-line px-2 text-xs" />
            <input aria-label="End date" type="date" value={dateTo} onChange={(event) => { setDateTo(event.target.value); resetPage(); }} className="h-9 min-w-0 rounded-md border border-line px-2 text-xs" />
          </div>
        </div>
      </Card>

      {reviews.isLoading ? <LoadingBlock rows={6} /> : reviews.isError ? (
        <ErrorState error={reviews.error.message} onRetry={reviews.refetch} />
      ) : (reviews.data?.results || []).length === 0 ? (
        <EmptyState title="No reviews match" description="Adjust or clear the active filters." />
      ) : (
        <Card>
          <div className="divide-y divide-line">
            {reviews.data.results.map((review) => (
              <article key={review.id} className="px-5 py-5">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="max-w-3xl">
                    <div className="mb-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <span className="font-medium text-slate-700">{review.review_id}</span>
                      <span>{review.review_date}</span>
                      <span>{review.city}</span>
                      <span>{review.platform}</span>
                      <span>Rating {review.rating}/5</span>
                    </div>
                    <p className="text-sm leading-6 text-ink">{review.review_text}</p>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-1">
                    {review.classifications.map((classification) => (
                      <span key={classification.id} className="rounded-md border border-line px-2 py-1 text-xs text-slate-600">
                        {classification.theme}{classification.sub_theme !== "NONE" ? ` · ${classification.sub_theme}` : ""}
                        <StatusBadge status={classification.sentiment} />
                      </span>
                    ))}
                  </div>
                </div>
              </article>
            ))}
          </div>
          <div className="flex items-center justify-between border-t border-line px-5 py-3">
            <p className="text-xs text-slate-500">{reviews.data.count} reviews</p>
            <div className="flex gap-2">
              <button type="button" disabled={!reviews.data.previous} onClick={() => setPage((value) => Math.max(1, value - 1))} className="rounded-md border border-line px-3 py-2 text-xs disabled:opacity-40">Previous</button>
              <button type="button" disabled={!reviews.data.next} onClick={() => setPage((value) => value + 1)} className="rounded-md border border-line px-3 py-2 text-xs disabled:opacity-40">Next</button>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
