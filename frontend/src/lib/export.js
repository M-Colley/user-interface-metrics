const NUMERIC = ['int', 'float']

/** Flat rows for all results. Image results are excluded. */
export function flattenResults (results, metrics) {
  const rows = []
  for (const [metricId, res] of Object.entries(results)) {
    const meta = metrics[metricId] || {}
    for (const r of res.results || []) {
      if (r.type === 'b64') continue
      rows.push({
        metric_id: metricId,
        metric: meta.name ?? metricId,
        result_id: r.id,
        result: r.name,
        type: r.type,
        value: r.value,
        percentile: r.percentile ?? null,
        judgment: r.judgment ?? null,
        label: r.label ?? null,
        execution_time: res.execution_time ?? null
      })
    }
  }
  return rows
}

function csvCell (v) {
  if (v === null || v === undefined) return ''
  const s = String(v)
  return /[",\r\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s
}

/** CSV with numeric results only. */
export function toCsv (results, metrics) {
  const rows = flattenResults(results, metrics).filter(r => NUMERIC.includes(r.type))
  const cols = ['metric_id', 'metric', 'result_id', 'result', 'type', 'value', 'percentile', 'judgment', 'label', 'execution_time']
  return [cols.join(','), ...rows.map(r => cols.map(c => csvCell(r[c])).join(','))].join('\r\n') + '\r\n'
}

/** JSON with all results. Image values are kept as base64. */
export function toJson (results, meta = {}) {
  return JSON.stringify({ ...meta, results }, null, 2)
}

export function download (filename, text, mime) {
  const url = URL.createObjectURL(new Blob([text], { type: mime }))
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
