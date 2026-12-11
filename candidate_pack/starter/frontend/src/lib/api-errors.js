function stringifyDetail(value) {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map(stringifyDetail).filter(Boolean).join("; ");
  if (value && typeof value === "object") {
    return Object.entries(value)
      .map(([key, detail]) => `${key}: ${stringifyDetail(detail)}`)
      .filter(Boolean)
      .join("; ");
  }
  return value == null ? "" : String(value);
}

export function formatApiError(body, status) {
  const duplicateIds = body?.detail?.duplicate_ids;
  if (Array.isArray(duplicateIds)) {
    const count = duplicateIds.length;
    return `This CSV contains ${count} review ID${count === 1 ? "" : "s"} already in the database. Import a CSV with new review IDs.`;
  }

  const detail = body?.detail ?? body?.message ?? body?.error ?? body;
  return stringifyDetail(detail) || `Request failed (${status})`;
}
