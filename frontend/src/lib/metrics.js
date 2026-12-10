/** Metrics shown for the GUI type. */
export function visibleMetrics (catalog, guiType) {
  return Object.values(catalog.metrics).filter(m => (m.gui_types || ['desktop', 'mobile']).includes(guiType))
}

/** Reason why a metric cannot run, or null. */
export function disabledReason (metric, inputKind) {
  if (metric.dom_required && inputKind !== 'url') return 'Needs the page DOM. Use a URL as input.'
  return null
}

/** Ids of selected metrics that are visible and enabled. */
export function effectiveSelection (catalog, selected, guiType, inputKind) {
  return visibleMetrics(catalog, guiType)
    .filter(m => selected[m.id] && !disabledReason(m, inputKind))
    .map(m => m.id)
}

export const SPEED_LABEL = ['Slow', 'Medium', 'Fast']
