<script setup>
import { computed } from 'vue'
import { store } from '../store.js'

const emit = defineEmits(['detail', 'image'])

const groups = computed(() => {
  const cat = store.catalog
  return cat.categories
    .map(c => ({ name: c.name, ids: c.metrics.filter(id => store.requested.includes(id)) }))
    .filter(g => g.ids.length)
})
const icon = j => ({ good: '✔', bad: '✖', normal: '●' }[j] || '')
const fmt = r => r.type === 'float' && typeof r.value === 'number' ? r.value.toFixed(4) : r.value
const pctText = p => `higher than ${Number(p).toFixed(1)}% of ALEXA_500 reference websites`
</script>

<template>
  <div v-for="g in groups" :key="g.name" class="card mb-4">
    <h3 class="card-header category-head h5 mb-0">{{ g.name }}</h3>
    <div class="table-responsive">
      <table class="table align-middle mb-0">
        <caption class="visually-hidden">{{ g.name }} results</caption>
        <thead>
          <tr>
            <th scope="col">Result</th><th scope="col">Value</th><th scope="col">Judgment</th>
            <th scope="col">Percentile</th><th scope="col">Time</th>
          </tr>
        </thead>
        <tbody v-for="id in g.ids" :key="id">
          <tr class="table-light">
            <th colspan="4" scope="rowgroup">{{ store.catalog.metrics[id].name }}</th>
            <td class="text-end">
              <button
                v-if="store.results[id]" class="btn btn-sm btn-outline-primary" type="button"
                @click="emit('detail', id)"
              >Details</button>
            </td>
          </tr>
          <tr v-if="!store.results[id]">
            <td colspan="5" class="text-muted">
              <span v-if="store.phase === 'running'" class="spinner-border spinner-border-sm me-2" aria-hidden="true" />
              {{ store.phase === 'running' ? 'Waiting for result' : 'No result received' }}
            </td>
          </tr>
          <tr v-else-if="store.results[id].error">
            <td colspan="5" class="text-danger" role="alert">Error: {{ store.results[id].error }}</td>
          </tr>
          <tr v-else-if="store.results[id].skipped">
            <td colspan="5" class="text-muted">Skipped.</td>
          </tr>
          <template v-else>
            <tr v-for="r in store.results[id].results" :key="r.id">
              <td>{{ r.name }}</td>
              <td>
                <button
                  v-if="r.type === 'b64'" type="button" class="btn p-0 border-0"
                  :aria-label="`Enlarge image: ${r.name}`" @click="emit('image', { title: r.name, src: 'data:image/png;base64,' + r.value })"
                >
                  <img class="thumb" :src="'data:image/png;base64,' + r.value" alt="">
                </button>
                <template v-else>{{ fmt(r) }}</template>
              </td>
              <td>
                <span v-if="r.judgment" :class="'judgment-' + r.judgment">
                  <span aria-hidden="true">{{ icon(r.judgment) }}</span> {{ r.label || r.judgment }}
                </span>
                <span v-else-if="r.label">{{ r.label }}</span>
                <span v-else class="text-muted">-</span>
              </td>
              <td>
                <template v-if="r.percentile !== null && r.percentile !== undefined">{{ pctText(r.percentile) }}</template>
                <span v-else class="text-muted">-</span>
              </td>
              <td class="text-nowrap">{{ store.results[id].execution_time?.toFixed(2) }} s</td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </div>
</template>
