<script setup>
import { nextTick, ref, watch } from 'vue'

const props = defineProps({ open: Boolean, title: String, labelId: { type: String, default: 'dlg-title' } })
const emit = defineEmits(['close'])
const dlg = ref(null)

// The body is rendered only while open, so children (charts) mount
// when the dialog is visible and have a real size.
watch(() => props.open, async open => {
  await nextTick()
  if (!dlg.value) return
  if (open && !dlg.value.open) dlg.value.showModal()
  if (!open && dlg.value.open) dlg.value.close()
}, { immediate: true, flush: 'post' })

function onBackdrop (e) {
  if (e.target === dlg.value) emit('close')
}
</script>

<template>
  <dialog ref="dlg" class="uim-dialog" :aria-labelledby="labelId" @close="emit('close')" @click="onBackdrop">
    <div v-if="open" class="p-3 p-md-4">
      <div class="d-flex justify-content-between align-items-start mb-3">
        <h2 :id="labelId" class="h4 mb-0">{{ title }}</h2>
        <button type="button" class="btn-close" aria-label="Close" @click="emit('close')" />
      </div>
      <slot />
      <div class="text-end mt-3">
        <button type="button" class="btn btn-outline-primary" @click="emit('close')">Close</button>
      </div>
    </div>
  </dialog>
</template>
