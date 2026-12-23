<template>
  <div class="page">
    <h1>订单管理台</h1>

    <div class="toolbar">
      <label>
        状态
        <select v-model="status" data-testid="status-filter" @change="onFilterChange">
          <option value="">全部</option>
          <option v-for="s in STATUSES" :key="s" :value="s">{{ s }}</option>
        </select>
      </label>
      <span class="muted" data-testid="total-count">共 {{ total }} 条</span>
    </div>

    <div v-if="error" class="error" data-testid="error-message">{{ error }}</div>

    <table>
      <thead>
        <tr>
          <th>订单号</th>
          <th>客户</th>
          <th>金额</th>
          <th>状态</th>
          <th>创建时间</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="o in items" :key="o.id" data-testid="order-row" :data-order-id="o.id">
          <td>{{ o.orderNo }}</td>
          <td>{{ o.customerName }}</td>
          <td>{{ Number(o.amount).toFixed(2) }}</td>
          <td><span class="badge" :class="o.status">{{ o.status }}</span></td>
          <td>{{ o.createdAt }}</td>
          <td>
            <button v-if="nextStatus(o.status)" data-testid="advance-status" @click="changeStatus(o)">
              {{ nextStatus(o.status) }}
            </button>
          </td>
        </tr>
        <tr v-if="!loading && items.length === 0">
          <td colspan="6" class="muted" data-testid="empty-row">暂无订单</td>
        </tr>
      </tbody>
    </table>

    <div class="pager">
      <button data-testid="prev-page" :disabled="page <= 1" @click="go(page - 1)">上一页</button>
      <button
        v-for="p in pageNumbers"
        :key="p"
        :class="{ active: p === page }"
        :data-testid="'page-' + p"
        @click="go(p)"
      >{{ p }}</button>
      <button data-testid="next-page" :disabled="page >= totalPages" @click="go(page + 1)">下一页</button>
      <span class="muted" data-testid="page-info">第 {{ page }} / {{ totalPages }} 页</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { fetchOrders, updateOrderStatus } from '../api'

const STATUSES = ['PENDING', 'PAID', 'SHIPPED', 'CANCELLED']
const NEXT = { PENDING: 'PAID', PAID: 'SHIPPED' }

const page = ref(1)
const size = ref(10)
const status = ref('')
const items = ref([])
const total = ref(0)
const loading = ref(false)
const error = ref('')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / size.value)))

const pageNumbers = computed(() => {
  const list = []
  for (let i = 1; i <= totalPages.value; i++) list.push(i)
  return list
})

function nextStatus(s) {
  return NEXT[s] || ''
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await fetchOrders({ page: page.value, size: size.value, status: status.value })
    items.value = data.items
    total.value = data.total
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function go(p) {
  if (p < 1) return
  page.value = p
  load()
}

function onFilterChange() {
  page.value = 1
  load()
}

async function changeStatus(order) {
  const next = nextStatus(order.status)
  if (!next) return
  try {
    await updateOrderStatus(order.id, next, order.version)
    await load()
  } catch (e) {
    error.value = e.status === 409 ? '订单已被他人修改，请刷新后重试' : e.message
    await load()
  }
}

onMounted(load)
</script>
