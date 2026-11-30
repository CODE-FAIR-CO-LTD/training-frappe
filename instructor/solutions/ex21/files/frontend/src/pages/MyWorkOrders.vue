<script setup lang="ts">
/**
 * EX21 reference solution — "My Work Orders" for technicians.
 *
 * - useList with an explicit assigned_technician filter: a user who is BOTH manager and
 *   technician would otherwise see every work order (the server only restricts pure technicians).
 * - Tabs for the two statuses a technician acts on, plus resetOnFilterChange for load-more.
 * - "Start" is a business action → call() via startMaintenance(), then reload the list.
 */
import { Button, LoadingText, TabButtons, toast, useList } from 'frappe-ui'
import { computed, ref } from 'vue'
import { startMaintenance } from '@/api/maintenance'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadMore from '@/components/LoadMore.vue'
import PageTitle from '@/components/PageTitle.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useSession } from '@/composables/useSession'
import { resetOnFilterChange } from '@/composables/useListFilters'
import type { WorkOrder } from '@/types'
import { errorMessage, formatDate } from '@/utils'

const { user } = useSession()

const tab = ref<'Open' | 'In Progress'>('Open')
const tabs = [
	{ label: 'รอเริ่มงาน', value: 'Open' },
	{ label: 'กำลังทำ', value: 'In Progress' },
]
const filters = computed(() => ({ assigned_technician: user.value, status: tab.value }))

const myWork = useList<WorkOrder>({
	doctype: 'Maintenance Work Order',
	fields: ['name', 'machine', 'machine_name', 'maintenance_type', 'status', 'planned_start_date', 'work_description'],
	filters: () => filters.value,
	orderBy: 'planned_start_date asc',
	limit: 20,
})
resetOnFilterChange(myWork, filters)

const starting = ref<string | null>(null)

async function start(workOrder: WorkOrder) {
	starting.value = workOrder.name
	try {
		await startMaintenance(workOrder.name)
		toast.success(`เริ่มงาน ${workOrder.name} แล้ว`)
		myWork.reload()
	} catch (e) {
		toast.error(errorMessage(e))
	} finally {
		starting.value = null
	}
}
</script>

<template>
	<PageTitle title="งานของฉัน" subtitle="ใบสั่งงานที่มอบหมายให้คุณ" />
	<TabButtons v-model="tab" :options="tabs" class="mb-4" />

	<ErrorState v-if="myWork.error" :error="myWork.error" @retry="myWork.reload()" />
	<LoadingText v-else-if="!myWork.data" />
	<EmptyState
		v-else-if="!myWork.data.length"
		icon="lucide-coffee"
		:title="tab === 'Open' ? 'ไม่มีงานรอเริ่ม' : 'ไม่มีงานที่กำลังทำ'"
	/>
	<template v-else>
		<ul class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
			<li v-for="wo in myWork.data" :key="wo.name" class="flex items-center justify-between gap-3 px-4 py-3">
				<RouterLink :to="`/work-orders/${wo.name}`" class="min-w-0 flex-1 hover:underline">
					<div class="flex items-center gap-2">
						<span class="font-medium">{{ wo.name }}</span>
						<StatusBadge :status="wo.status" />
					</div>
					<div class="text-base">{{ wo.machine_name }} · {{ wo.maintenance_type }}</div>
					<div class="truncate text-sm text-ink-gray-5">
						{{ formatDate(wo.planned_start_date) }} — {{ wo.work_description || 'ไม่มีรายละเอียด' }}
					</div>
				</RouterLink>
				<Button
					v-if="wo.status === 'Open'"
					variant="solid"
					icon-left="lucide-play"
					label="เริ่มงาน"
					:loading="starting === wo.name"
					@click="start(wo)"
				/>
				<Button v-else label="ปิดงาน" :route="`/work-orders/${wo.name}`" />
			</li>
		</ul>
		<LoadMore :count="myWork.data.length" :has-next-page="myWork.hasNextPage" :loading="myWork.loading" @more="myWork.next()" />
	</template>
</template>
