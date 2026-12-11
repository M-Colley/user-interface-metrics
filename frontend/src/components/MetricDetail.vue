<script setup>
import { computed } from 'vue'
import BaseDialog from './BaseDialog.vue'
import Rating from './Rating.vue'
import ReferenceHistogram from './ReferenceHistogram.vue'
import { store } from '../store.js'
import { SPEED_LABEL } from '../lib/metrics.js'

const props = defineProps({ metric: Object, result: Object })
defineEmits(['close'])

const numeric = computed(() => (props.result?.results || []).filter(r => (r.type === 'int' || r.type === 'float') && r.value !== null))
function doi (ref) {
  return ref.doi ? `https://doi.org/${ref.doi}` : null
}
</script>

<template>
  <BaseDialog :open="!!metric" :title="metric?.name" label-id="metric-detail-title" @close="$emit('close')">
    <template v-if="metric">
      <p>{{ metric.description }}</p>
      <dl class="row">
        <dt class="col-sm-3">Evidence</dt>
        <dd class="col-sm-9"><Rating :value="metric.evidence" label="Evidence" /></dd>
        <dt class="col-sm-3">Relevance</dt>
        <dd class="col-sm-9"><Rating :value="metric.relevance" label="Relevance" /></dd>
        <dt class="col-sm-3">Speed</dt>
        <dd class="col-sm-9">{{ SPEED_LABEL[metric.speed] }}</dd>
        <dt class="col-sm-3">References</dt>
        <dd class="col-sm-9">
          <ol class="mb-0 ps-3">
            <li v-for="(r, i) in metric.references" :key="i">
              {{ r.citation }}
              <a v-if="doi(r)" :href="doi(r)" target="_blank" rel="noopener">DOI</a>
              <a v-else-if="r.url" :href="r.url" target="_blank" rel="noopener">Link</a>
            </li>
          </ol>
        </dd>
      </dl>
      <template v-if="store.referenceDataset">
      <h3 class="h5">Reference distribution</h3>
      <p class="small text-muted">Histogram of this metric over the reference websites. The red line marks your value.</p>
      <p v-if="!numeric.length" class="text-muted">This metric has no numeric results.</p>
      <ReferenceHistogram
        v-for="r in numeric" :key="r.id"
        :dataset="store.referenceDataset" :result-id="r.id" :name="r.name" :value="Number(r.value)"
      />
      </template>
    </template>
  </BaseDialog>
</template>
