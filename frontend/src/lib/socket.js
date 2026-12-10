export function wsUrl () {
  const proto = location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${proto}//${location.host}/ws`
}

/**
 * Open a socket, send one execute message, dispatch server messages.
 * handlers: { onMessage(msg), onClose({ clean, finished }) }
 * Returns { close() }.
 */
export function execute (payload, { onMessage, onFailure }, url = wsUrl()) {
  let finished = false
  let ws
  try {
    ws = new WebSocket(url)
  } catch (e) {
    onFailure(`Cannot open a connection to the server: ${e.message}`)
    return { close () {} }
  }
  ws.onopen = () => ws.send(JSON.stringify({ type: 'execute', ...payload }))
  ws.onmessage = ev => {
    let msg
    try {
      msg = JSON.parse(ev.data)
    } catch {
      onFailure('The server sent an unreadable message.')
      return
    }
    if (msg.type === 'done' || msg.type === 'error') finished = true
    onMessage(msg)
  }
  ws.onerror = () => {
    if (!finished) {
      finished = true
      onFailure('The connection to the server failed.')
    }
  }
  ws.onclose = ev => {
    if (!finished) {
      finished = true
      onFailure(`The connection closed before the analysis finished (code ${ev.code}).`)
    }
  }
  return { close () { finished = true; ws.close() } }
}
