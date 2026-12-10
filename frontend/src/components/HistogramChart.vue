<script setup>
import { computed } from 'vue'
import { Bar } from 'vue-chartjs'
import { BarElement, CategoryScale, Chart as ChartJS, LinearScale, Tooltip } from 'chart.js'
import { formatNumber } from '../lib/histogram.js'

ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip)

const props = defineProps({
  histogram: { type: Object, required: true }, // from buildHistogram()
  value: { type: Number, required: true },
  xLabel: String
})

const reduced = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
const PRIMARY = '#5b3f86'

// Draws the quartile lines and the marker for the current value.
const markerPlugin = {
  id: 'uimMarkers',
  afterDatasetsDraw (chart, _args, opts) {
    const { ctx, chartArea, scales } = chart
    if (!opts || !scales.x) return
    const px = pos => scales.x.getPixelForValue(pos - 0.5)
    ctx.save()
    ctx.font = '12px sans-serif'
    ctx.textAlign = 'center'
    ;(opts.quartiles || []).forEach((q, i) => {
      if (q === null) return
      const x = px(q)
      ctx.strokeStyle = '#6c757d'
      ctx.setLineDash([4, 4])
      ctx.lineWidth = 1
      ctx.beginPath(); ctx.moveTo(x, chartArea.top); ctx.lineTo(x, chartArea.bottom); ctx.stroke()
      ctx.setLineDash([])
      ctx.fillStyle = '#495057'
      ctx.fillText(`Q${i + 1}`, x, chartArea.top - 4)
    })
    if (opts.marker !== null && opts.marker !== undefined) {
      const x = px(opts.marker)
      ctx.strokeStyle = '#b02a37'
      ctx.lineWidth = 2
      ctx.beginPath(); ctx.moveTo(x, chartArea.top); ctx.lineTo(x, chartArea.bottom); ctx.stroke()
      ctx.fillStyle = '#b02a37'
      ctx.fillText(opts.text, Math.min(Math.max(x, chartArea.left + 30), chartArea.right - 30), chartArea.top - 16)
    }
    ctx.restore()
  }
}

const data = computed(() => ({
  labels: props.histogram.labels,
  datasets: [{
    label: 'Reference websites',
    data: props.histogram.counts,
    backgroundColor: props.histogram.counts.map((_, i) => i === props.histogram.valueBin ? PRIMARY : 'rgba(91, 63, 134, 0.35)'),
    categoryPercentage: 1,
    barPercentage: 0.9
  }]
}))

const options = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  animation: reduced ? false : undefined,
  layout: { padding: { top: 28 } },
  plugins: {
    legend: { display: false },
    uimMarkers: {
      marker: props.histogram.marker,
      quartiles: props.histogram.quartileMarkers,
      text: `Your value: ${formatNumber(props.value)}`
    }
  },
  scales: {
    x: { title: { display: true, text: props.xLabel || 'Value' }, grid: { display: false } },
    y: { min: 0, max: props.histogram.yMax, title: { display: true, text: 'Number of websites' }, ticks: { precision: 0 } }
  }
}))
</script>

<template>
  <div class="chart-box">
    <Bar :data="data" :options="options" :plugins="[markerPlugin]" />
  </div>
</template>
