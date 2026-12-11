import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useTheme, useThemes } from "../lib/queries";
import { Card, CardHeader, EmptyState, ErrorState, LoadingBlock, PageHeader } from "../components/ui";

export default function Themes() {
  const [searchParams, setSearchParams] = useSearchParams();
  const themes = useThemes();
  const list = themes.data || [];
  const initial = searchParams.get("theme");
  const [selectedId, setSelectedId] = useState(initial || "");
  useEffect(() => {
    if (!selectedId && list.length) setSelectedId(String(list[0].id));
  }, [list, selectedId]);
  useEffect(() => {
    if (selectedId) setSearchParams({ theme: selectedId }, { replace: true });
  }, [selectedId, setSearchParams]);

  const detail = useTheme(selectedId);
  if (themes.isLoading) return <LoadingBlock />;
  if (themes.isError) return <ErrorState error={themes.error.message} onRetry={themes.refetch} />;

  return (
    <div className="space-y-6">
      <PageHeader title="Themes" description="Explore discovered topics and sub-theme volume." />
      {list.length === 0 ? (
        <EmptyState title="No themes discovered" description="Themes appear after a CSV import has completed processing." />
      ) : (
        <div className="grid gap-5 xl:grid-cols-[320px_minmax(0,1fr)]">
          <Card>
            <CardHeader title="Theme directory" description={`${list.length} active themes`} />
            <div className="divide-y divide-line">
              {list.map((theme) => {
                const active = String(theme.id) === String(selectedId);
                return (
                  <button
                    type="button"
                    key={theme.id}
                    onClick={() => setSelectedId(String(theme.id))}
                    className={`w-full px-5 py-4 text-left ${active ? "bg-indigo-50/60" : "hover:bg-slate-50"}`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-ink">{theme.name}</span>
                      <span className="text-xs text-slate-500">{theme.review_count}</span>
                    </div>
                    <div className="mt-3 flex h-1.5 overflow-hidden rounded-full bg-slate-100">
                      {["positive", "negative", "neutral"].map((sentiment, index) => {
                        const total = theme.sentiments[sentiment] + theme.sentiments.neutral + theme.sentiments.positive + theme.sentiments.negative;
                        const width = total ? (theme.sentiments[sentiment] / total) * 100 : 0;
                        return <span key={sentiment} style={{ width: `${width}%` }} className={index === 0 ? "bg-emerald-500" : index === 1 ? "bg-rose-500" : "bg-slate-300"} />;
                      })}
                    </div>
                  </button>
                );
              })}
            </div>
          </Card>

          <Card>
            {detail.isLoading ? <div className="p-5"><LoadingBlock rows={3} /></div> : detail.isError ? (
              <div className="p-5"><ErrorState error={detail.error.message} onRetry={detail.refetch} /></div>
            ) : detail.data ? (
              <>
                <CardHeader
                  title={detail.data.name}
                  description={`${detail.data.review_count} distinct reviews`}
                  action={<span className="rounded-md bg-slate-100 px-2 py-1 font-mono text-xs text-slate-500">{detail.data.slug}</span>}
                />
                <div className="overflow-x-auto">
                  <table className="w-full text-left">
                    <thead>
                      <tr className="border-b border-line text-xs uppercase tracking-[0.08em] text-slate-500">
                        <th className="px-5 py-3 font-medium">Sub-theme</th>
                        <th className="px-5 py-3 font-medium">Review volume</th>
                        <th className="px-5 py-3 font-medium">Share</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {(detail.data.subthemes || []).map((subtheme) => (
                        <tr key={subtheme.id}>
                          <td className="px-5 py-4 text-sm font-medium text-ink">
                            <Link
                              to={`/reviews?theme=${detail.data.id}&sub_theme=${subtheme.id}`}
                              className="hover:text-accent"
                            >
                              {subtheme.name}
                            </Link>
                          </td>
                          <td className="px-5 py-4 text-sm text-slate-600">{subtheme.review_count}</td>
                          <td className="px-5 py-4 text-sm text-slate-600">
                            {detail.data.review_count ? `${Math.round((subtheme.review_count / detail.data.review_count) * 100)}%` : "0%"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {(detail.data.subthemes || []).length === 0 && (
                    <div className="p-5"><EmptyState title="No sub-themes" description="This theme has classifications without sub-theme labels." /></div>
                  )}
                </div>
              </>
            ) : null}
          </Card>
        </div>
      )}
    </div>
  );
}
