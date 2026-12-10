<script setup>
import { computed } from 'vue'
import { store } from '../store.js'

const done = computed(() => Object.keys(store.results).length)
const pct = computed(() => store.total ? Math.round(100 * done.value / store.total) : 0)
const label = computed(() => store.preview
  ? `${done.value} of ${store.total} metrics finished`
  : 'Capturing the interface')
</script>

<template>
  <div class="my-3" role="status" aria-live="polite">
    <div class="d-flex justify-content-between small mb-1"><span>{{ label }}</span><span>{{ pct }}%</span></div>
    <div class="progress" role="progressbar" aria-label="Analysis progress" :aria-valuenow="pct" aria-valuemin="0" aria-valuemax="100">
      <div class="progress-bar progress-bar-striped progress-bar-animated" :style="{ width: pct + '%' }" />
    </div>
  </div>
</template>
