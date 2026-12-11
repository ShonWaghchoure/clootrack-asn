import { AlertCircle, RefreshCw } from "lucide-react";

export function PageHeader({ title, description, action }) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <h1 className="text-[26px] font-semibold tracking-[-0.025em] text-ink">{title}</h1>
        {description && <p className="mt-1 text-sm text-slate-500">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Card({ children, className = "" }) {
  return <section className={`rounded-lg border border-line bg-white ${className}`}>{children}</section>;
}

export function CardHeader({ title, description, action }) {
  return (
    <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
      <div>
        <h2 className="text-sm font-semibold text-ink">{title}</h2>
        {description && <p className="mt-1 text-xs text-slate-500">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function MetricCard({ label, value, detail, icon: Icon, tone = "neutral" }) {
  const toneClass = {
    neutral: "bg-slate-100 text-slate-600",
    positive: "bg-emerald-50 text-emerald-700",
    negative: "bg-rose-50 text-rose-700",
  }[tone];
  return (
    <Card className="p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.08em] text-slate-500">{label}</p>
          <p className="mt-3 text-[28px] font-semibold tracking-[-0.03em] text-ink">{value}</p>
          {detail && <p className="mt-1 text-xs text-slate-500">{detail}</p>}
        </div>
        {Icon && <div className={`grid h-9 w-9 place-items-center rounded-md ${toneClass}`}><Icon size={17} /></div>}
      </div>
    </Card>
  );
}

export function Skeleton({ className = "" }) {
  return <div className={`skeleton rounded bg-slate-100 ${className}`} />;
}

export function LoadingBlock({ rows = 4 }) {
  return (
    <Card className="p-5">
      <div className="space-y-3">
        {Array.from({ length: rows }).map((_, index) => <Skeleton key={index} className="h-10 w-full" />)}
      </div>
    </Card>
  );
}

export function EmptyState({ title = "No data", description, action }) {
  return (
    <Card className="px-6 py-12 text-center">
      <p className="font-medium text-ink">{title}</p>
      {description && <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </Card>
  );
}

export function ErrorState({ error, onRetry, title = "Unable to load this view" }) {
  return (
    <Card className="flex items-start gap-3 border-rose-200 bg-rose-50 px-5 py-4">
      <AlertCircle size={18} className="mt-0.5 shrink-0 text-rose-600" />
      <div className="flex-1">
        <p className="text-sm font-medium text-rose-900">{title}</p>
        <p className="mt-1 text-sm text-rose-700">{error}</p>
      </div>
      {onRetry && (
        <button type="button" onClick={onRetry} className="inline-flex items-center gap-1.5 rounded-md border border-rose-200 bg-white px-3 py-2 text-xs font-medium text-rose-800">
          <RefreshCw size={13} /> Retry
        </button>
      )}
    </Card>
  );
}

export function StatusBadge({ status }) {
  const normalized = String(status || "").toLowerCase();
  const styles = {
    completed: "bg-emerald-50 text-emerald-700",
    ok: "bg-emerald-50 text-emerald-700",
    processing: "bg-indigo-50 text-indigo-700",
    pending: "bg-amber-50 text-amber-700",
    failed: "bg-rose-50 text-rose-700",
    positive: "bg-emerald-50 text-emerald-700",
    negative: "bg-rose-50 text-rose-700",
    neutral: "bg-slate-100 text-slate-600",
  };
  return (
    <span className={`inline-flex rounded-full px-2 py-1 text-xs font-medium capitalize ${styles[normalized] || "bg-slate-100 text-slate-600"}`}>
      {normalized || "unknown"}
    </span>
  );
}
