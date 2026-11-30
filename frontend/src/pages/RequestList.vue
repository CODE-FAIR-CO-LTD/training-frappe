<script setup lang="ts">
/**
 * Maintenance Request List — useList() with tab filters, plus business actions with call().
 *
 * Approve / Reject are NOT generic updates (status is changed by the Workflow, the
 * server records the reviewer, sends notifications ...). They go through the custom
 * API functions in src/api/maintenance.ts. After an action the list is reloaded.
 */
import { Button, LoadingText, TabButtons, dialog, toast, useList } from 'frappe-ui'
import { computed, ref } from 'vue'
import { approveRequest, createWorkOrder, rejectRequest } from '@/api/maintenance'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadMore from '@/components/LoadMore.vue'
import PageTitle from '@/components/PageTitle.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useSession } from '@/composables/useSession'
import { resetOnFilterChange } from '@/composables/useListFilters'
import { router } from '@/router'
import type { MaintenanceRequest } from '@/types'
import { errorMessage, formatDate } from '@/utils'

const { isManager, user } = useSession()

const tab = ref('Open')
const tabs = [
	{ label: 'รอพิจารณา', value: 'Open' },
	{ label: 'ร่าง', value: 'Draft' },
	{ label: 'อนุมัติแล้ว', value: 'Approved' },
	{ label: 'ไม่อนุมัติ', value: 'Rejected' },
	{ label: 'ทั้งหมด', value: '' },
]
const filters = computed(() => ({ status: tab.value || undefined }))

const requests = useList<MaintenanceRequest>({
	doctype: 'Maintenance Request',
	fields: ['name', 'machine', 'machine_name', 'priority', 'status', 'request_date', 'requested_by', 'problem_description'],
	filters: () => filters.value,
	orderBy: 'creation desc',
	limit: 20,
})
resetOnFilterChange(requests, filters)

function approve(request: MaintenanceRequest) {
	dialog.confirm({
		title: `อนุมัติ ${request.name}?`,
		message: `${request.machine_name}: ${request.problem_description}`,
		confirmLabel: 'อนุมัติ',
		theme: 'green',
		// Throwing inside onConfirm shows the message inside the dialog (e.g. self-approval).
		async onConfirm() {
			try {
				await approveRequest(request.name)
			} catch (e) {
				throw new Error(errorMessage(e))
			}
			toast.success(`อนุมัติ ${request.name} แล้ว`)
			requests.reload()
		},
	})
}

function reject(request: MaintenanceRequest) {
	dialog.prompt({
		title: `ไม่อนุมัติ ${request.name}`,
		message: 'ผู้แจ้งจะเห็นเหตุผลนี้',
		fields: [{ name: 'comment', type: 'textarea', label: 'เหตุผล', required: true }],
		confirmLabel: 'ไม่อนุมัติ',
		theme: 'red',
		async onConfirm({ values }) {
			try {
				await rejectRequest(request.name, values.comment)
			} catch (e) {
				throw new Error(errorMessage(e))
			}
			toast.success(`บันทึกการไม่อนุมัติ ${request.name} แล้ว`)
			requests.reload()
		},
	})
}

async function makeWorkOrder(request: MaintenanceRequest) {
	try {
		// Idempotent on the server: a second click returns the same work order.
		const wo = await createWorkOrder({ maintenance_request: request.name })
		toast.success(wo.changed ? `สร้างใบสั่งงาน ${wo.name} แล้ว` : `มีใบสั่งงาน ${wo.name} อยู่แล้ว`)
		router.push(`/work-orders/${wo.name}`)
	} catch (e) {
		toast.error(errorMessage(e))
	}
}
</script>

<template>
	<PageTitle title="คำขอซ่อมบำรุง" subtitle="แจ้งปัญหาเครื่องจักรและติดตามผลการพิจารณา">
		<template #actions>
			<Button variant="solid" icon-left="lucide-plus" label="แจ้งปัญหา" route="/requests/new" />
		</template>
	</PageTitle>

	<TabButtons v-model="tab" :options="tabs" class="mb-4" />

	<ErrorState v-if="requests.error" :error="requests.error" @retry="requests.reload()" />
	<LoadingText v-else-if="!requests.data" />
	<EmptyState v-else-if="!requests.data.length" icon="lucide-clipboard-list" title="ไม่มีคำขอในสถานะนี้">
		<Button label="แจ้งปัญหาใหม่" route="/requests/new" />
	</EmptyState>
	<template v-else>
		<ul class="divide-y divide-outline-gray-1 rounded-lg border border-outline-gray-2">
			<li v-for="r in requests.data" :key="r.name" class="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
				<div class="min-w-0 flex-1">
					<div class="flex items-center gap-2">
						<RouterLink :to="`/requests/${r.name}`" class="font-medium hover:underline">{{ r.name }}</RouterLink>
						<StatusBadge :status="r.status" />
						<StatusBadge :status="r.priority" />
					</div>
					<div class="mt-1 text-base">
						<RouterLink :to="`/machines/${r.machine}`" class="hover:underline">{{ r.machine_name }}</RouterLink>
						— {{ r.problem_description }}
					</div>
					<div class="mt-1 text-sm text-ink-gray-5">{{ formatDate(r.request_date) }} · {{ r.requested_by }}</div>
				</div>
				<div v-if="isManager" class="flex gap-2">
					<template v-if="r.status === 'Open' && r.requested_by !== user">
						<Button theme="green" label="อนุมัติ" @click="approve(r)" />
						<Button theme="red" variant="outline" label="ไม่อนุมัติ" @click="reject(r)" />
					</template>
					<Button v-if="r.status === 'Approved'" icon-left="lucide-wrench" label="ใบสั่งงาน" @click="makeWorkOrder(r)" />
				</div>
				<a :href="`/app/maintenance-request/${r.name}`" class="text-sm text-ink-gray-5 hover:text-ink-gray-8">Desk</a>
			</li>
		</ul>
		<LoadMore
			:count="requests.data.length"
			:has-next-page="requests.hasNextPage"
			:loading="requests.loading"
			@more="requests.next()"
		/>
	</template>
</template>
