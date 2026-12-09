<script setup>
defineProps({ value: Number, label: String, max: { type: Number, default: 5 } })
</script>

<template>
  <span :aria-label="`${label}: ${value} of ${max}`" role="img" class="text-nowrap">
    <span aria-hidden="true">{{ '★'.repeat(value) }}{{ '☆'.repeat(max - value) }}</span>
  </span>
</template>
