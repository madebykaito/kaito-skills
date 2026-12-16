/** Keep growth, decline and exposure candidates in a compact report bundle. */
export function selectDiagnosticRows(rows, keyField, perView = 20) {
  const views = [
    (r) => r.clicks || 0,
    (r) => r.clicksPrev || 0,
    (r) => r.impressions || 0,
    (r) => r.impressionsPrev || 0,
    (r) => r.rowPresentCurrent && r.rowPresentPrevious
      ? Math.abs((r.clicks || 0) - (r.clicksPrev || 0)) : 0,
  ];
  const selected = new Map();
  for (const score of views) {
    for (const row of [...rows].sort((a, b) => score(b) - score(a)).slice(0, perView)) {
      selected.set(row[keyField], row);
    }
  }
  return [...selected.values()].sort((a, b) =>
    Math.max(b.clicks || 0, b.clicksPrev || 0) - Math.max(a.clicks || 0, a.clicksPrev || 0)
  );
}
