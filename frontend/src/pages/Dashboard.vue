<script setup lang="ts">
/**
 * Dashboard — demonstrates useCall() for a custom GET API.
 *
 * useCall({ url }) sends the request immediately and gives reactive
 * `data`, `loading` and `error`. `reload()` sends it again.
 * The numbers are permission-aware: the server counts only documents this user may read.
 */
import { Button, LoadingText, useCall } from 'frappe-ui'
import { computed } from 'vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import PageTitle from '@/components/PageTitle.vue'
import StatCard from '@/components/StatCard.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import type { DashboardSummary } from '@/types'
import { formatCurrency, formatDate } from '@/utils'

const summary = useCall<DashboardSummary>({
	url: '/api/v2/method/factory_training.api.dashboard.get_summary',
})

const requests = computed(() => summary.data?.requests_by_status ?? {})
const workOrders = computed(() => summary.data?.work_orders_by_status ?? {})
const openWork = computed(() => (workOrders.value.Open ?? 0) + (workOrders.value['In Progress'] ?? 0))
</script>

<template>
	<PageTitle title="แดชบอร์ด" subtitle="ภาพรวมงานซ่อมบำรุงที่คุณมีสิทธิ์เห็น">
		<template #actions>
			<Button icon-left="lucide-refresh-cw" label="รีเฟรช" :loading="summary.loading" @click="summary.reload()" />
		</template>
	</PageTitle>

	<ErrorState v-if="summary.error" :error="summary.error" @retry="summary.reload()" />
	<LoadingText v-else-if="!summary.data" />

	<template v-else>
		<div class="grid grid-cols-2 gap-4 md:grid-cols-4">
			<StatCard
				v-if="summary.data.requests_by_status"
				label="คำขอรอพิจารณา"
				icon="lucide-clipboard-list"
				:value="requests.Open ?? 0"
				:hint="`ร่าง ${requests.Draft ?? 0} · อนุมัติแล้ว ${requests.Approved ?? 0}`"
			/>
			<StatCard
				v-if="summary.data.work_orders_by_status"
				label="งานที่ยังไม่เสร็จ"
				icon="lucide-wrench"
				:value="openWork"
				:hint="`กำลังทำ ${workOrders['In Progress'] ?? 0}`"
			/>
			<StatCard
				v-if="summary.data.work_orders_by_status"
				label="งานเสร็จแล้ว"
				icon="lucide-circle-check"
				:value="workOrders.Completed ?? 0"
			/>
			<StatCard
				v-if="summary.data.total_cost_this_month !== undefined"
				label="ค่าซ่อมเดือนนี้"
				icon="lucide-banknote"
				:value="formatCurrency(summary.data.total_cost_this_month)"
			/>
		</div>

		<div class="mt-8 grid gap-6 lg:grid-cols-2">
			<section v-if="summary.data.machines_due">
				<h2 class="mb-3 text-lg font-semibold">เครื่องจักรที่ถึงกำหนดบำรุงรักษา</h2>
				<EmptyState
					v-if="!summary.data.machines_due.length"
					icon="lucide-calendar-check"
					title="ไม่มีเครื่องจักรถึงกำหนด"
				/>
				<ul v-else class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
					<li v-for="m in summary.data.machines_due" :key="m.name" class="flex items-center justify-between px-4 py-2">
						<RouterLink :to="`/machines/${m.name}`" class="hover:underline">
							<div class="font-medium">{{ m.machine_name }}</div>
							<div class="text-sm text-ink-gray-5">{{ m.name }} · {{ m.location }}</div>
						</RouterLink>
						<div class="text-right text-sm">
							<div>{{ formatDate(m.next_maintenance_date) }}</div>
							<StatusBadge :status="m.status" />
						</div>
					</li>
				</ul>
			</section>

			<section v-if="summary.data.top_machines_by_cost_this_month">
				<h2 class="mb-3 text-lg font-semibold">ค่าซ่อมสูงสุดเดือนนี้</h2>
				<EmptyState
					v-if="!summary.data.top_machines_by_cost_this_month.length"
					icon="lucide-banknote"
					title="ยังไม่มีงานที่ปิดในเดือนนี้"
				/>
				<ul v-else class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
					<li
						v-for="row in summary.data.top_machines_by_cost_this_month"
						:key="row.machine"
						class="flex items-center justify-between px-4 py-2"
					>
						<div>
							<div class="font-medium">{{ row.machine_name }}</div>
							<div class="text-sm text-ink-gray-5">{{ row.work_orders }} ใบสั่งงาน</div>
						</div>
						<div class="font-medium">{{ formatCurrency(row.total_cost) }}</div>
					</li>
				</ul>
			</section>
		</div>
	</template>
</template>
