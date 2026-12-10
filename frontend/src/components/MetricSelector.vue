<script setup>
import { computed } from 'vue'
import Rating from './Rating.vue'
import { SPEED_LABEL, disabledReason, visibleMetrics } from '../lib/metrics.js'

// `selected` is a reactive object { metricId: boolean } owned by the parent.
const props = defineProps({ catalog: Object, guiType: String, inputKind: String, selected: Object })

const visibleIds = computed(() => new Set(visibleMetrics(props.catalog, props.guiType).map(m => m.id)))

const groups = computed(() => props.catalog.categories
  .map(c => ({
    name: c.name,
    metrics: c.metrics.filter(id => visibleIds.value.has(id)).map(id => props.catalog.metrics[id])
  }))
  .filter(g => g.metrics.length))

const enabled = metrics => metrics.filter(m => !disabledReason(m, props.inputKind))
const allOn = metrics => enabled(metrics).length > 0 && enabled(metrics).every(m => props.selected[m.id])
const someOn = metrics => enabled(metrics).some(m => props.selected[m.id])

function setAll (metrics, on) {
  enabled(metrics).forEach(m => { props.selected[m.id] = on })
}
const everything = computed(() => groups.value.flatMap(g => g.metrics))
</script>

<template>
  <fieldset>
    <legend class="h5">Metrics</legend>
    <div class="form-check mb-3">
      <input
        id="sel-all" class="form-check-input" type="checkbox"
        :checked="allOn(everything)" :indeterminate="someOn(everything) && !allOn(everything)"
        @change="setAll(everything, $event.target.checked)"
      >
      <label class="form-check-label fw-bold" for="sel-all">Select all metrics</label>
    </div>
    <div v-for="(g, gi) in groups" :key="g.name" class="card mb-3">
      <div class="card-header category-head d-flex align-items-center">
        <div class="form-check mb-0">
          <input
            :id="`cat-${gi}`" class="form-check-input" type="checkbox"
            :checked="allOn(g.metrics)" :indeterminate="someOn(g.metrics) && !allOn(g.metrics)"
            :disabled="!enabled(g.metrics).length"
            @change="setAll(g.metrics, $event.target.checked)"
          >
          <label class="form-check-label" :for="`cat-${gi}`">{{ g.name }}</label>
        </div>
      </div>
      <div class="table-responsive">
        <table class="table table-sm align-middle mb-0">
          <thead>
            <tr>
              <th scope="col">Metric</th>
              <th scope="col">Evidence</th>
              <th scope="col">Relevance</th>
              <th scope="col">Speed</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in g.metrics" :key="m.id">
              <td>
                <div class="form-check">
                  <input
                    :id="`m-${m.id}`" v-model="selected[m.id]" class="form-check-input" type="checkbox"
                    :disabled="!!disabledReason(m, inputKind)" :aria-describedby="`d-${m.id}`"
                  >
                  <label class="form-check-label" :for="`m-${m.id}`">{{ m.name }}</label>
                </div>
                <div :id="`d-${m.id}`" class="small text-muted ms-4">
                  {{ m.description }}
                  <span v-if="disabledReason(m, inputKind)" class="text-danger d-block">{{ disabledReason(m, inputKind) }}</span>
                </div>
              </td>
              <td><Rating :value="m.evidence" label="Evidence" /></td>
              <td><Rating :value="m.relevance" label="Relevance" /></td>
              <td>{{ SPEED_LABEL[m.speed] }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <p v-if="!groups.length" class="text-muted">No metrics are available for this GUI type.</p>
  </fieldset>
</template>
