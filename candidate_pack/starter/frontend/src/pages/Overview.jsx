import { Inbox, MessageSquareText, Smile, Meh, Frown, ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { useOverview, useThemes, useReviews } from "../lib/queries";
import { Card, CardHeader, EmptyState, ErrorState, MetricCard, LoadingBlock, StatusBadge } from "../components/ui";

export default function Overview() {
  const overview = useOverview();
  const themes = useThemes();
  const recent = useReviews({ page: 1, page_size: 5 });

  if (overview.isLoading || themes.isLoading) return <LoadingBlock />;
  if (overview.isError) return <ErrorState error={overview.error.message} onRetry={overview.refetch} />;

  const data = overview.data;
  const sentiment = data.sentiments || {};
  const mainThemes = (themes.data || []).slice(0, 5);
  const latestJob = data.job;

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-[26px] font-semibold tracking-[-0.025em] text-ink">Overview</h1>
          <p className="mt-1 text-sm text-slate-500">A concise view of your imported review portfolio.</p>
        </div>
        <Link to="/import" className="hidden rounded-md border border-line bg-white px-3 py-2 text-sm font-medium text-ink shadow-sm sm:block">
          Import CSV
        </Link>
      </div>

      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4" aria-label="Portfolio metrics">
        <MetricCard label="Total reviews" value={data.total_reviews || 0} detail="Imported rows" icon={Inbox} />
        <MetricCard label="Positive" value={sentiment.positive || 0} detail="Classification records" icon={Smile} tone="positive" />
        <MetricCard label="Negative" value={sentiment.negative || 0} detail="Classification records" icon={Frown} tone="negative" />
        <MetricCard label="Neutral" value={sentiment.neutral || 0} detail="Classification records" icon={Meh} />
      </section>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_minmax(280px,.65fr)]">
        <Card>
          <CardHeader title="Main themes" description="Distinct review volume and sentiment mix" action={<Link to="/themes" className="text-xs font-medium text-accent">View all</Link>} />
          {themes.isError ? (
            <div className="p-5"><ErrorState error={themes.error.message} onRetry={themes.refetch} /></div>
          ) : mainThemes.length === 0 ? (
            <div className="p-5"><EmptyState title="No themes yet" description="Import a CSV and wait for processing to complete." /></div>
          ) : (
            <div className="divide-y divide-line">
              {mainThemes.map((theme) => {
                const total = theme.sentiments.positive + theme.sentiments.negative + theme.sentiments.neutral;
                const positive = total ? (theme.sentiments.positive / total) * 100 : 0;
                const negative = total ? (theme.sentiments.negative / total) * 100 : 0;
                const neutral = total ? 100 - positive - negative : 0;
                return (
                  <Link key={theme.id} to={`/themes?theme=${theme.id}`} className="group flex items-center gap-4 px-5 py-4 hover:bg-slate-50">
                    <div className="min-w-[120px]">
                      <p className="text-sm font-medium text-ink">{theme.name}</p>
                      <p className="mt-0.5 text-xs text-slate-500">{theme.review_count} reviews</p>
                    </div>
                    <div className="flex h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                      <div style={{ width: `${positive}%` }} className="bg-emerald-500" />
                      <div style={{ width: `${negative}%` }} className="bg-rose-500" />
                      <div style={{ width: `${neutral}%` }} className="bg-slate-300" />
                    </div>
                    <ArrowRight size={15} className="text-slate-300 group-hover:text-slate-600" />
                  </Link>
                );
              })}
            </div>
          )}
        </Card>

        <Card>
          <CardHeader title="Processing" description="Latest import status" />
          {latestJob ? (
            <div className="p-5">
              <div className="flex items-center justify-between">
                <StatusBadge status={latestJob.status} />
                <span className="text-xs text-slate-500">Job #{latestJob.id}</span>
              </div>
              <div className="mt-5 flex items-end justify-between">
                <div>
                  <p className="text-2xl font-semibold text-ink">{latestJob.progress}%</p>
                  <p className="mt-1 text-xs text-slate-500">{latestJob.processed_count} of {latestJob.review_count} processed</p>
                </div>
              </div>
              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-slate-100">
                <div className="h-full rounded-full bg-accent" style={{ width: `${latestJob.progress}%` }} />
              </div>
            </div>
          ) : (
            <div className="p-5"><EmptyState title="No imports" description="Upload your first review CSV." /></div>
          )}
        </Card>
      </div>

      <Card>
        <CardHeader title="Recent reviews" description="Most recent matching rows" action={<Link to="/reviews" className="text-xs font-medium text-accent">View reviews</Link>} />
        {recent.isLoading ? (
          <div className="p-5"><LoadingBlock rows={3} /></div>
        ) : recent.isError ? (
          <div className="p-5"><ErrorState error={recent.error.message} onRetry={recent.refetch} /></div>
        ) : (recent.data?.results || []).length === 0 ? (
          <div className="p-5"><EmptyState title="No recent reviews" /></div>
        ) : (
          <div className="divide-y divide-line">
            {recent.data.results.map((review) => (
              <div key={review.id} className="grid gap-2 px-5 py-4 sm:grid-cols-[90px_minmax(0,1fr)_150px] sm:items-start">
                <span className="text-xs font-medium text-slate-500">{review.review_id}</span>
                <p className="line-clamp-2 text-sm text-ink">{review.review_text}</p>
                <div className="flex flex-wrap gap-1 sm:justify-end">
                  {review.classifications.map((classification) => (
                    <StatusBadge key={classification.id} status={classification.sentiment} />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
