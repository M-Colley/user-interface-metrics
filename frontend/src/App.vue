<script setup>
import { computed, onMounted, ref } from 'vue'
import { store, loadCatalog, resetRun, startRun } from './store.js'
import { download, toCsv, toJson } from './lib/export.js'
import InputForm from './components/InputForm.vue'
import ProgressPanel from './components/ProgressPanel.vue'
import ResultsTable from './components/ResultsTable.vue'
import MetricDetail from './components/MetricDetail.vue'
import BaseDialog from './components/BaseDialog.vue'

onMounted(loadCatalog)

const detailId = ref(null)
const image = ref(null)
const hasResults = computed(() => Object.keys(store.results).length > 0)
const detailMetric = computed(() => detailId.value ? store.catalog.metrics[detailId.value] : null)

function exportJson () {
  download('uim-results.json', toJson(store.results, { version: store.catalog.version, duration: store.duration }), 'application/json')
}
function exportCsv () {
  download('uim-results.csv', toCsv(store.results, store.catalog.metrics), 'text/csv')
}
</script>

<template>
  <div class="container py-4">
    <a class="visually-hidden-focusable" href="#main">Skip to content</a>
    <header class="mb-4">
      <h1 class="display-6">User Interface Metrics (UIM)</h1>
      <p class="lead">Compute interface metrics for a web page or a screenshot.</p>
    </header>

    <main id="main">
      <div v-if="store.catalogError" class="alert alert-danger" role="alert">
        {{ store.catalogError }}
        <button class="btn btn-sm btn-outline-danger ms-2" @click="loadCatalog">Retry</button>
      </div>
      <p v-else-if="!store.catalog" role="status">Loading metrics...</p>

      <template v-else>
        <InputForm v-if="store.phase === 'idle'" :catalog="store.catalog" @submit="startRun" />

        <template v-else>
          <div class="d-flex flex-wrap gap-2 mb-3">
            <button class="btn btn-primary" type="button" @click="resetRun">New analysis</button>
            <button class="btn btn-outline-primary" type="button" :disabled="!hasResults" @click="exportJson">Export JSON</button>
            <button class="btn btn-outline-primary" type="button" :disabled="!hasResults" @click="exportCsv">Export CSV (numeric)</button>
          </div>

          <div v-if="store.error" class="alert alert-danger" role="alert">
            <strong>{{ store.error.code === 'validation' ? 'Input rejected' : 'Analysis failed' }}:</strong>
            {{ store.error.message }}
            <ul v-if="store.error.details" class="mb-0 mt-2">
              <li v-for="(d, i) in store.error.details" :key="i">{{ typeof d === 'string' ? d : JSON.stringify(d) }}</li>
            </ul>
          </div>

          <ProgressPanel v-if="store.phase === 'running'" />
          <p v-if="store.phase === 'done'" class="text-muted" role="status">Finished in {{ store.duration?.toFixed(1) }} s.</p>

          <section v-if="store.preview" class="mb-4">
            <h2 class="h4">Preview</h2>
            <div class="row g-3">
              <div class="col-md-6"><img class="preview-img" :src="'data:image/png;base64,' + store.preview" alt="Captured interface"></div>
              <div v-for="(s, i) in store.segments" :key="i" class="col-md-6">
                <img class="preview-img" :src="'data:image/png;base64,' + s" :alt="`Segmentation ${i + 1}`">
              </div>
            </div>
          </section>

          <section>
            <h2 class="h4">Results</h2>
            <ResultsTable @detail="id => (detailId = id)" @image="img => (image = img)" />
          </section>
        </template>
      </template>
    </main>

    <MetricDetail :metric="detailMetric" :result="detailId ? store.results[detailId] : null" @close="detailId = null" />
    <BaseDialog :open="!!image" :title="image?.title" label-id="image-title" @close="image = null">
      <img v-if="image" class="modal-img" :src="image.src" :alt="image.title">
    </BaseDialog>

    <footer class="mt-5 pt-3 border-top small text-muted">
      <p class="mb-1">
        UIM is based on <a href="https://github.com/aalto-ui/aim" target="_blank" rel="noopener">Aalto Interface Metrics (AIM) by the User Interfaces group, Aalto University</a>.
      </p>
      <p class="mb-0">
        <a href="https://github.com/M-Colley/user-interface-metrics" target="_blank" rel="noopener">UIM repository</a>
        <span v-if="store.catalog"> &middot; version {{ store.catalog.version }}</span>
      </p>
    </footer>
  </div>
</template>
