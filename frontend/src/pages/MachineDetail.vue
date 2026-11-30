<script setup lang="ts">
/**
 * Machine Detail — demonstrates useDoc() (one document) next to useList() (related rows).
 *
 * `name` comes from the route (/machines/:name) as a prop (props: true in router.ts).
 * useDoc fetches GET /api/v2/document/Machine/<name>; passing a getter keeps it in sync
 * when the user navigates from one machine to another.
 */
import { Button, LoadingText, useDoc, useList } from 'frappe-ui'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import PageTitle from '@/components/PageTitle.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import type { Machine, WorkOrder } from '@/types'
import { formatCurrency, formatDate } from '@/utils'

const props = defineProps<{ name: string }>()

const machine = useDoc<Machine>({ doctype: 'Machine', name: () => props.name })

const workOrders = useList<WorkOrder>({
	doctype: 'Maintenance Work Order',
	fields: ['name', 'status', 'maintenance_type', 'technician_name', 'actual_end_date', 'total_cost'],
	filters: () => ({ machine: props.name }),
	orderBy: 'creation desc',
	limit: 10,
})
</script>

<template>
	<ErrorState v-if="machine.error" :error="machine.error" @retry="machine.reload()" />
	<LoadingText v-else-if="!machine.doc" />

	<template v-else>
		<PageTitle :title="machine.doc.machine_name" :subtitle="machine.doc.name">
			<template #actions>
				<Button
					v-if="!['Retired', 'Inactive'].includes(machine.doc.status)"
					variant="solid"
					icon-left="lucide-triangle-alert"
					label="แจ้งปัญหา"
					:route="{ path: '/requests/new', query: { machine: machine.doc.name } }"
				/>
			</template>
		</PageTitle>

		<div class="grid gap-4 rounded-lg border border-outline-gray-2 p-4 md:grid-cols-3">
			<div><div class="text-sm text-ink-gray-5">สถานะ</div><StatusBadge :status="machine.doc.status" /></div>
			<div><div class="text-sm text-ink-gray-5">ประเภท</div>{{ machine.doc.machine_category || '—' }}</div>
			<div><div class="text-sm text-ink-gray-5">ที่ตั้ง</div>{{ machine.doc.location || '—' }}</div>
			<div><div class="text-sm text-ink-gray-5">ผู้ผลิต / รุ่น</div>{{ machine.doc.manufacturer }} {{ machine.doc.model }}</div>
			<div><div class="text-sm text-ink-gray-5">Serial Number</div>{{ machine.doc.serial_number || '—' }}</div>
			<div><div class="text-sm text-ink-gray-5">ติดตั้งเมื่อ</div>{{ formatDate(machine.doc.installation_date) }}</div>
			<div><div class="text-sm text-ink-gray-5">บำรุงรักษาล่าสุด</div>{{ formatDate(machine.doc.last_maintenance_date) }}</div>
			<div><div class="text-sm text-ink-gray-5">บำรุงรักษาครั้งถัดไป</div>{{ formatDate(machine.doc.next_maintenance_date) }}</div>
		</div>
		<p v-if="machine.doc.description" class="mt-3 text-base text-ink-gray-6">{{ machine.doc.description }}</p>

		<h2 class="mb-3 mt-8 text-lg font-semibold">ประวัติใบสั่งงานซ่อม</h2>
		<ErrorState v-if="workOrders.error" :error="workOrders.error" @retry="workOrders.reload()" />
		<LoadingText v-else-if="!workOrders.data" />
		<EmptyState v-else-if="!workOrders.data.length" title="ยังไม่มีใบสั่งงานที่คุณมีสิทธิ์เห็น" />
		<ul v-else class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
			<li v-for="wo in workOrders.data" :key="wo.name" class="flex items-center justify-between px-4 py-2">
				<RouterLink :to="`/work-orders/${wo.name}`" class="hover:underline">
					<div class="font-medium">{{ wo.name }}</div>
					<div class="text-sm text-ink-gray-5">{{ wo.maintenance_type }} · {{ wo.technician_name || 'ยังไม่มอบหมาย' }}</div>
				</RouterLink>
				<div class="flex items-center gap-3 text-sm">
					<span>{{ formatCurrency(wo.total_cost) }}</span>
					<StatusBadge :status="wo.status" />
				</div>
			</li>
		</ul>
	</template>
</template>
