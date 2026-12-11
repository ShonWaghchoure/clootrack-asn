import assert from "node:assert/strict";
import test from "node:test";

import { formatApiError } from "./api-errors.js";

test("formats duplicate review IDs as a useful import message", () => {
  assert.equal(
    formatApiError(
      { error: "invalid_csv", detail: { duplicate_ids: ["R-1", "R-2"] } },
      400,
    ),
    "This CSV contains 2 review IDs already in the database. Import a CSV with new review IDs.",
  );
});

test("formats nested validation details without coercing objects", () => {
  assert.equal(
    formatApiError({ detail: { rows: ["Row 2: invalid review date."] } }, 400),
    "rows: Row 2: invalid review date.",
  );
});
