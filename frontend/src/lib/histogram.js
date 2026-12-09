// Pure helpers for reference-distribution histograms. No DOM, no Chart.js.

const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 2 })

export function formatNumber (v) {
  return Number.isFinite(v) ? compact.format(v) : String(v)
}

/** Peak count of the histogram. */
export function peakCount (counts) {
  return counts.length ? Math.max(...counts) : 0
}

/** Upstream issue #53: y-axis max is ceil(peak * 1.2), at least 1. */
export function yAxisMax (counts) {
  return Math.max(1, Math.ceil(peakCount(counts) * 1.2))
}

/**
 * Validate and normalise a /api/reference response.
 * Returns null when the response cannot be drawn.
 */
export function normalizeReference (ref) {
  if (!ref || !Array.isArray(ref.edges) || !Array.isArray(ref.counts)) return null
  const counts = ref.counts.map(Number)
  const edges = ref.edges.map(Number)
  if (counts.length === 0 || edges.length !== counts.length + 1) return null
  if (counts.some(c => !Number.isFinite(c)) || edges.some(e => !Number.isFinite(e))) return null
  return { ...ref, counts, edges }
}

/** Bin labels: lower edge of each bin. */
export function binLabels (edges) {
  return edges.slice(0, -1).map(formatNumber)
}

/** Index of the bin that contains value, clamped to the first and last bin. */
export function binIndex (value, edges) {
  const n = edges.length - 1
  if (!(value > edges[0])) return 0
  if (value >= edges[n]) return n - 1
  let i = 0
  while (i < n - 1 && value >= edges[i + 1]) i++
  return i
}

/**
 * Position of value on the bin axis, in bin units (0 = left edge of first bin,
 * n = right edge of last bin). Values outside the edges are clamped.
 */
export function markerPosition (value, edges) {
  const n = edges.length - 1
  if (!Number.isFinite(value)) return null
  if (value <= edges[0]) return 0
  if (value >= edges[n]) return n
  const i = binIndex(value, edges)
  const width = edges[i + 1] - edges[i]
  return i + (width > 0 ? (value - edges[i]) / width : 0)
}

/** Whether value lies outside the reference range. */
export function isOutOfRange (value, edges) {
  return value < edges[0] || value > edges[edges.length - 1]
}

/** Everything the chart component needs, computed in one place. */
export function buildHistogram (ref, value) {
  const r = normalizeReference(ref)
  if (!r) return null
  return {
    labels: binLabels(r.edges),
    counts: r.counts,
    yMax: yAxisMax(r.counts),
    valueBin: binIndex(value, r.edges),
    marker: markerPosition(value, r.edges),
    quartileMarkers: (r.quartiles || []).map(q => markerPosition(q, r.edges)),
    outOfRange: isOutOfRange(value, r.edges)
  }
}
