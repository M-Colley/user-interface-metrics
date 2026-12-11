<script setup>
import { computed, watch } from 'vue'
import { store, loadReference } from '../store.js'
import { buildHistogram } from '../lib/histogram.js'
import HistogramChart from './HistogramChart.vue'

const props = defineProps({ dataset: String, resultId: String, name: String, value: Number })

// Fetch when the component mounts (dialog open) or the id changes.
watch(() => [props.dataset, props.resultId], ([d, id]) => loadReference(d, id), { immediate: true })

const ref_ = computed(() => store.references[`${props.dataset}/${props.resultId}`] || { status: 'loading' })
const histogram = computed(() => ref_.value.status === 'ok' ? buildHistogram(ref_.value.data, props.value) : null)
</script>

<template>
  <section class="mb-4">
    <h3 class="h6">{{ name }}: {{ value }}</h3>
    <p v-if="ref_.status === 'loading'" class="text-muted" role="status">Loading reference distribution...</p>
    <p v-else-if="ref_.status === 'none'" class="text-muted">No reference distribution available.</p>
    <div v-else-if="ref_.status === 'error'" class="alert alert-warning" role="alert">
      The reference distribution could not be loaded: {{ ref_.message }}
      <button class="btn btn-sm btn-outline-primary ms-2" @click="loadReference(dataset, resultId)">Retry</button>
    </div>
    <p v-else-if="!histogram" class="text-muted">No reference distribution available (invalid data).</p>
    <template v-else>
      <HistogramChart :key="`${dataset}/${resultId}`" :histogram="histogram" :value="value" :x-label="name" />
      <p class="small text-muted mb-0">
        Reference: {{ ref_.data.description || ref_.data.dataset }} (n = {{ ref_.data.n }})
        <span v-if="histogram.outOfRange">Your value lies outside the reference range; the marker is drawn at the nearest edge.</span>
        Dashed lines mark the quartiles.
      </p>
    </template>
  </section>
</template>
