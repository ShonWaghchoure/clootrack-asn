import { useEffect, useState } from "react";
import { CheckCircle2, Download, FileSpreadsheet, UploadCloud, AlertCircle } from "lucide-react";
import { useExport, useImport, useJob, useOverview } from "../lib/queries";
import { useQueryClient } from "@tanstack/react-query";
import { Card, CardHeader, ErrorState, PageHeader, StatusBadge } from "../components/ui";

export default function ImportPage() {
  const [file, setFile] = useState(null);
  const [fileError, setFileError] = useState("");
  const [jobId, setJobId] = useState(null);
  const importMutation = useImport();
  const overview = useOverview();
  const job = useJob(jobId);
  const exportMutation = useExport();
  const queryClient = useQueryClient();

  useEffect(() => {
    if (!jobId && overview.data?.job?.id) setJobId(overview.data.job.id);
  }, [jobId, overview.data?.job?.id]);

  useEffect(() => {
    const status = job.data?.status;
    if (status === "completed") {
      queryClient.invalidateQueries({ queryKey: ["overview"] });
      queryClient.invalidateQueries({ queryKey: ["themes"] });
      queryClient.invalidateQueries({ queryKey: ["reviews"] });
      queryClient.invalidateQueries({ queryKey: ["trends"] });
    }
  }, [job.data?.status, queryClient]);

  function validateAndSet(upload) {
    setFileError("");
    if (!upload) return;
    if (!upload.name.toLowerCase().endsWith(".csv")) {
      setFileError("Choose a .csv file.");
      setFile(null);
      return;
    }
    if (upload.size > 5 * 1024 * 1024) {
      setFileError("CSV exceeds the 5 MB limit.");
      setFile(null);
      return;
    }
    setFile(upload);
  }

  function submit(event) {
    event.preventDefault();
    setFileError("");
    if (!file) {
      setFileError("Select a CSV file to continue.");
      return;
    }
    importMutation.mutate(file, {
      onSuccess: (result) => setJobId(result.job.id),
    });
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Import" description="Upload review data for classification and analysis." />
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <Card>
          <CardHeader title="CSV file" description="UTF-8 encoded; maximum 1,000 rows and 5 MB" />
          <form onSubmit={submit} className="p-5">
            <label
              htmlFor="csv-file"
              className={`flex min-h-52 flex-col items-center justify-center rounded-lg border border-dashed px-6 text-center ${
                fileError ? "border-rose-300 bg-rose-50/40" : "border-slate-300 bg-slate-50"
              }`}
            >
              {file ? <FileSpreadsheet size={28} className="text-accent" /> : <UploadCloud size={28} className="text-slate-400" />}
              <span className="mt-3 text-sm font-medium text-ink">{file ? file.name : "Choose a CSV file"}</span>
              <span className="mt-1 text-xs text-slate-500">{file ? `${Math.ceil(file.size / 1024)} KB` : "or drag and drop is not required"}</span>
              <input
                id="csv-file"
                type="file"
                accept=".csv,text/csv"
                className="sr-only"
                onChange={(event) => validateAndSet(event.target.files?.[0])}
              />
            </label>
            {fileError && (
              <div role="alert" className="mt-3 flex items-center gap-2 text-sm text-rose-700">
                <AlertCircle size={15} /> {fileError}
              </div>
            )}
            {importMutation.isError && (
              <div className="mt-3"><ErrorState title="Import failed" error={importMutation.error.message} onRetry={() => importMutation.reset()} /></div>
            )}
            <button
              type="submit"
              disabled={!file || importMutation.isPending}
              className="mt-4 inline-flex h-9 items-center rounded-md bg-ink px-4 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              {importMutation.isPending ? "Starting import…" : "Start import"}
            </button>
          </form>
        </Card>

        <Card>
          <CardHeader title="Processing status" description="Most recent import" />
          <div className="p-5">
            {!jobId ? (
              <p className="text-sm text-slate-500">No import has been started in this session.</p>
            ) : job.isLoading ? (
              <p className="text-sm text-slate-500">Loading job status…</p>
            ) : job.isError ? (
              <ErrorState error={job.error.message} onRetry={job.refetch} />
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <StatusBadge status={job.data.status} />
                  <span className="text-xs text-slate-500">Job #{job.data.id}</span>
                </div>
                {job.data.status === "completed" && (
                  <div className="space-y-3">
                    <div className="flex items-center gap-2 text-sm text-emerald-700">
                      <CheckCircle2 size={16} /> Processing complete
                    </div>
                    <button
                      type="button"
                      onClick={() => exportMutation.mutate()}
                      disabled={exportMutation.isPending}
                      className="inline-flex h-9 w-full items-center justify-center gap-2 rounded-md border border-line bg-white text-sm font-medium text-ink disabled:opacity-50"
                    >
                      <Download size={15} />
                      {exportMutation.isPending ? "Preparing export…" : "Download labels.csv"}
                    </button>
                    {exportMutation.isError && (
                      <p role="alert" className="text-xs text-rose-700">{exportMutation.error.message}</p>
                    )}
                  </div>
                )}
                <div>
                  <div className="flex justify-between text-xs text-slate-500">
                    <span>{job.data.processed_count} processed</span>
                    <span>{job.data.progress}%</span>
                  </div>
                  <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-100">
                    <div className="h-full rounded-full bg-accent" style={{ width: `${job.data.progress}%` }} />
                  </div>
                </div>
                <dl className="grid grid-cols-2 gap-3 text-xs">
                  <div><dt className="text-slate-500">Total reviews</dt><dd className="mt-1 font-medium text-ink">{job.data.review_count}</dd></div>
                  <div><dt className="text-slate-500">Failed reviews</dt><dd className="mt-1 font-medium text-ink">{job.data.failed_count}</dd></div>
                </dl>
                {job.data.error && <p className="text-xs text-slate-500">{job.data.error}</p>}
              </div>
            )}
          </div>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="text-sm font-semibold text-ink">Required columns</h2>
        <p className="mt-2 text-sm leading-6 text-slate-600">
          <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">review_id</code>,{" "}
          <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">date</code>,{" "}
          <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">review_text</code>. Optional columns: city, platform, and rating.
        </p>
      </Card>
    </div>
  );
}
