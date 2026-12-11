import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiDownload, apiFetch } from "./api";

export function useOverview() {
  return useQuery({ queryKey: ["overview"], queryFn: () => apiFetch("/api/overview"), retry: 1 });
}

export function useThemes() {
  return useQuery({ queryKey: ["themes"], queryFn: () => apiFetch("/api/themes"), retry: 1 });
}

export function useTheme(themeId) {
  return useQuery({
    queryKey: ["theme", themeId],
    queryFn: () => apiFetch(`/api/themes/${themeId}`),
    enabled: Boolean(themeId),
  });
}

export function useReviews(params) {
  const query = new URLSearchParams(params);
  return useQuery({
    queryKey: ["reviews", params],
    queryFn: () => apiFetch(`/api/reviews?${query}`),
    retry: 1,
  });
}

export function useTrends(params) {
  const query = new URLSearchParams(params);
  return useQuery({
    queryKey: ["trends", params],
    queryFn: () => apiFetch(`/api/trends?${query}`),
    retry: 1,
  });
}

export function useHealth() {
  return useQuery({ queryKey: ["health"], queryFn: () => apiFetch("/api/health"), retry: 1 });
}

export function useImport() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: async (file) => {
      const form = new FormData();
      form.append("file", file);
      return apiFetch("/api/import", { method: "POST", body: form });
    },
    onSuccess: (result) => {
      client.invalidateQueries({ queryKey: ["overview"] });
      client.invalidateQueries({ queryKey: ["themes"] });
      client.invalidateQueries({ queryKey: ["trends"] });
      if (result?.job?.id) client.invalidateQueries({ queryKey: ["job", result.job.id] });
    },
  });
}

export function useJob(jobId) {
  return useQuery({
    queryKey: ["job", jobId],
    queryFn: () => apiFetch(`/api/jobs/${jobId}`),
    enabled: Boolean(jobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "pending" || status === "processing" ? 2000 : false;
    },
  });
}

export function useExport() {
  return useMutation({
    mutationFn: () => apiDownload("/api/export/labels.csv", "labels.csv"),
  });
}
