const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json' },
    ...options
  })
  const text = await res.text()
  const body = text ? JSON.parse(text) : null
  if (!res.ok) {
    const err = new Error((body && body.message) || `HTTP ${res.status}`)
    err.status = res.status
    err.body = body
    throw err
  }
  return body
}

export function fetchOrders({ page, size, status }) {
  const params = new URLSearchParams({ page: String(page), size: String(size) })
  if (status) {
    params.set('status', status)
  }
  return request(`/orders?${params.toString()}`)
}

export function updateOrderStatus(id, status, version) {
  return request(`/orders/${id}/status`, {
    method: 'PUT',
    body: JSON.stringify({ status, version })
  })
}
