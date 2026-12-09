<script setup>
import { computed, reactive, ref, watch } from 'vue'
import MetricSelector from './MetricSelector.vue'
import { effectiveSelection } from '../lib/metrics.js'
import { MIN_SIZE, checkImageFile, validateUrl } from '../lib/validation.js'

const props = defineProps({ catalog: Object, busy: Boolean })
const emit = defineEmits(['submit'])

const inputKind = ref('url')
const guiType = ref('desktop')
const url = ref('')
const file = ref(null)
const image = ref(null) // { dataUrl, width, height }
const errors = reactive({ url: null, file: null, metrics: null })
const selected = reactive({})

watch(() => props.catalog, c => {
  if (c) Object.values(c.metrics).forEach(m => { if (!(m.id in selected)) selected[m.id] = true })
}, { immediate: true })

const minSize = computed(() => MIN_SIZE[guiType.value])

async function checkFile () {
  image.value = null
  errors.file = null
  if (!file.value) return
  const res = await checkImageFile(file.value, guiType.value)
  errors.file = res.error
  if (!res.error) image.value = res
}
function onFile (e) {
  file.value = e.target.files[0] || null
  checkFile()
}
// Re-check dimensions when the GUI type changes.
watch(guiType, () => { if (file.value) checkFile() })

async function onSubmit () {
  errors.url = errors.file = errors.metrics = null
  if (inputKind.value === 'url') {
    errors.url = validateUrl(url.value)
  } else {
    if (!file.value) errors.file = 'Choose an image file.'
    else if (!image.value) await checkFile()
  }
  const ids = effectiveSelection(props.catalog, selected, guiType.value, inputKind.value)
  if (!ids.length) errors.metrics = 'Select at least one metric.'
  if (errors.url || errors.file || errors.metrics) return
  emit('submit', {
    input: inputKind.value,
    url: inputKind.value === 'url' ? url.value.trim() : null,
    data: inputKind.value === 'image' ? image.value.dataUrl : null,
    filename: inputKind.value === 'image' ? file.value.name : null,
    metrics: Object.fromEntries(ids.map(id => [id, true])),
    gui_type: guiType.value
  })
}
</script>

<template>
  <form novalidate @submit.prevent="onSubmit">
    <div class="row g-3 mb-3">
      <fieldset class="col-md-6">
        <legend class="h5">Input</legend>
        <div class="form-check form-check-inline">
          <input id="in-url" v-model="inputKind" class="form-check-input" type="radio" value="url">
          <label class="form-check-label" for="in-url">URL</label>
        </div>
        <div class="form-check form-check-inline">
          <input id="in-image" v-model="inputKind" class="form-check-input" type="radio" value="image">
          <label class="form-check-label" for="in-image">Image upload</label>
        </div>
      </fieldset>
      <div class="col-md-6">
        <label for="gui-type" class="form-label h5">GUI type</label>
        <select id="gui-type" v-model="guiType" class="form-select">
          <option value="desktop">Desktop (minimum 1280 x 800 px)</option>
          <option value="mobile">Mobile (minimum 390 x 844 px)</option>
        </select>
      </div>
    </div>

    <div v-if="inputKind === 'url'" class="mb-3">
      <label for="url-input" class="form-label">Page URL</label>
      <input
        id="url-input" v-model="url" type="url" class="form-control" :class="{ 'is-invalid': errors.url }"
        placeholder="https://www.example.com" aria-describedby="url-error" autocomplete="url"
      >
      <div id="url-error" class="invalid-feedback" role="alert">{{ errors.url }}</div>
    </div>
    <div v-else class="mb-3">
      <label for="file-input" class="form-label">Screenshot (PNG, JPEG, or WebP, maximum 5 MB, at least {{ minSize.width }} x {{ minSize.height }} px)</label>
      <input
        id="file-input" type="file" class="form-control" :class="{ 'is-invalid': errors.file }"
        accept="image/png,image/jpeg,image/webp" aria-describedby="file-error" @change="onFile"
      >
      <div id="file-error" class="invalid-feedback" role="alert">{{ errors.file }}</div>
      <div v-if="image" class="form-text">Image size: {{ image.width }} x {{ image.height }} px.</div>
    </div>

    <MetricSelector :catalog="catalog" :gui-type="guiType" :input-kind="inputKind" :selected="selected" />
    <div v-if="errors.metrics" class="text-danger mb-2" role="alert">{{ errors.metrics }}</div>

    <button type="submit" class="btn btn-primary btn-lg mt-2" :disabled="busy">Run analysis</button>
  </form>
</template>
