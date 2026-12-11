import { reactive } from 'vue'
import { execute } from './lib/socket.js'

export const store = reactive({
  catalog: null,
  catalogError: null,
  phase: 'idle', // idle | running | done | failed
  preview: null,
  segments: [],
  results: {}, // metric id -> result message
  total: 0,
  requested: [],
  duration: null,
  referenceDataset: null, // dataset of the percentiles and histograms; null if none
  error: null, // { message, details, code }
  references: {} // dataset/result id -> { status: 'loading'|'ok'|'none'|'error', data, message }
})

let connection = null

export async function loadCatalog () {
  store.catalogError = null
  try {
    const res = await fetch('/api/metrics')
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    store.catalog = await res.json()
  } catch (e) {
    store.catalogError = `Cannot load the metric list from the server: ${e.message}`
  }
}

export function resetRun () {
  if (connection) connection.close()
  connection = null
  Object.assign(store, { phase: 'idle', preview: null, segments: [], results: {}, total: 0, requested: [], duration: null, referenceDataset: null, error: null })
}

export function startRun (payload) {
  resetRun()
  store.phase = 'running'
  store.requested = Object.keys(payload.metrics)
  store.total = store.requested.length
  connection = execute(payload, {
    onMessage (msg) {
      switch (msg.type) {
        case 'preview': store.preview = msg.image; store.referenceDataset = msg.reference_dataset ?? null; break
        case 'segments': store.segments.push(msg.image); break
        case 'result': store.results[msg.metric] = msg; break
        case 'done': store.duration = msg.duration; store.phase = 'done'; break
        case 'error':
          store.error = { code: msg.code, message: msg.message, details: msg.details || null }
          store.phase = 'failed'
          break
      }
    },
    onFailure (message) {
      store.error = { code: 'connection', message, details: null }
      store.phase = 'failed'
    }
  })
}

/** Load the reference distribution once per dataset and result id. 404 means none exists. */
export async function loadReference (dataset, resultId) {
  const key = `${dataset}/${resultId}`
  const cached = store.references[key]
  if (cached && cached.status !== 'error') return
  store.references[key] = { status: 'loading' }
  try {
    const res = await fetch(`/api/reference/${encodeURIComponent(resultId)}?dataset=${encodeURIComponent(dataset)}`)
    if (res.status === 404) {
      store.references[key] = { status: 'none' }
    } else if (!res.ok) {
      throw new Error(`HTTP ${res.status}`)
    } else {
      store.references[key] = { status: 'ok', data: await res.json() }
    }
  } catch (e) {
    store.references[key] = { status: 'error', message: e.message }
  }
}
