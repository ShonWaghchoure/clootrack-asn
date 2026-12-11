import { formatApiError } from "./api-errors";

const configuredBaseUrl = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/$/, "");

export function apiUrl(path) {
  if (/^https?:\/\//i.test(path)) return path;
  if (!configuredBaseUrl) return path;
  return `${configuredBaseUrl}/${path.replace(/^\/+/, "")}`;
}

export async function apiFetch(path, options) {
  const response = await fetch(apiUrl(path), options);
  const contentType = response.headers.get("content-type") || "";
  const body = contentType.includes("json") ? await response.json() : await response.text();
  if (!response.ok) {
    throw new Error(formatApiError(body, response.status));
  }
  return body;
}

export async function apiDownload(path, filename) {
  const response = await fetch(apiUrl(path));
  if (!response.ok) {
    let detail = "Export is not available.";
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("json")) {
      detail = formatApiError(await response.json(), response.status);
    }
    throw new Error(detail);
  }
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
  return true;
}
