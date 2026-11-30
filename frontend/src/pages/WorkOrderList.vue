<script setup lang="ts">
/**
 * Work Order List.
 *
 * Technicians automatically see ONLY their own work orders: the server adds
 * `assigned_technician = <user>` to the query (permission_query_conditions hook in
 * hooks.py). The frontend sends the same request for everybody.
 */
import { FormControl, LoadingText, TabButtons, useList } from 'frappe-ui'
import { computed, ref } from 'vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadMore from '@/components/LoadMore.vue'
import PageTitle from '@/components/PageTitle.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useSession } from '@/composables/useSession'
import { resetOnFilterChange } from '@/composables/useListFilters'
import type { WorkOrder } from '@/types'
import { formatCurrency, formatDate } from '@/utils'

const { isTechnician, isManager } = useSession()

const tab = ref('active')
const tabs = [
	{ label: 'ยังไม่เสร็จ', value: 'active' },
	{ label: 'เสร็จแล้ว', value: 'Completed' },
	{ label: 'ทั้งหมด', value: '' },
]
const search = ref('')
const filters = computed(() => ({
	status: tab.value === 'active' ? (['in', ['Draft', 'Open', 'In Progress']] as [string, string[]]) : tab.value || undefined,
	machine_name: ['like', search.value] as [string, string],
}))

const workOrders = useList<WorkOrder>({
	doctype: 'Maintenance Work Order',
	fields: ['name', 'machine', 'machine_name', 'maintenance_type', 'status', 'technician_name', 'planned_start_date', 'total_cost'],
	filters: () => filters.value,
	orderBy: 'creation desc',
	limit: 20,
})
resetOnFilterChange(workOrders, filters)

const subtitle = computed(() =>
	isTechnician.value && !isManager.value ? 'งานที่มอบหมายให้คุณ' : 'งานซ่อมบำรุงทั้งหมด',
)
</script>

<template>
	<PageTitle title="ใบสั่งงานซ่อม" :subtitle="subtitle" />

	<div class="mb-4 flex flex-wrap items-center gap-3">
		<TabButtons v-model="tab" :options="tabs" />
		<FormControl v-model="search" type="text" placeholder="ค้นหาชื่อเครื่องจักร..." class="w-64" />
	</div>

	<ErrorState v-if="workOrders.error" :error="workOrders.error" @retry="workOrders.reload()" />
	<LoadingText v-else-if="!workOrders.data" />
	<EmptyState v-else-if="!workOrders.data.length" icon="lucide-wrench" title="ไม่มีใบสั่งงาน" />
	<template v-else>
		<div class="overflow-hidden rounded-lg border border-outline-gray-2">
			<table class="w-full text-left text-base">
				<thead class="bg-surface-gray-1 text-sm text-ink-gray-6">
					<tr>
						<th class="px-4 py-2 font-medium">เลขที่</th>
						<th class="px-4 py-2 font-medium">เครื่องจักร</th>
						<th class="px-4 py-2 font-medium">ประเภท</th>
						<th class="px-4 py-2 font-medium">ช่าง</th>
						<th class="px-4 py-2 font-medium">วันที่วางแผน</th>
						<th class="px-4 py-2 text-right font-medium">ต้นทุน</th>
						<th class="px-4 py-2 font-medium">สถานะ</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-outline-gray-1">
					<tr v-for="wo in workOrders.data" :key="wo.name" class="hover:bg-surface-gray-1">
						<td class="px-4 py-2">
							<RouterLink :to="`/work-orders/${wo.name}`" class="font-medium hover:underline">{{ wo.name }}</RouterLink>
						</td>
						<td class="px-4 py-2">{{ wo.machine_name }}</td>
						<td class="px-4 py-2 text-ink-gray-6">{{ wo.maintenance_type }}</td>
						<td class="px-4 py-2 text-ink-gray-6">{{ wo.technician_name || '—' }}</td>
						<td class="px-4 py-2">{{ formatDate(wo.planned_start_date) }}</td>
						<td class="px-4 py-2 text-right">{{ formatCurrency(wo.total_cost) }}</td>
						<td class="px-4 py-2"><StatusBadge :status="wo.status" /></td>
					</tr>
				</tbody>
			</table>
		</div>
		<LoadMore
			:count="workOrders.data.length"
			:has-next-page="workOrders.hasNextPage"
			:loading="workOrders.loading"
			@more="workOrders.next()"
		/>
	</template>
</template>
