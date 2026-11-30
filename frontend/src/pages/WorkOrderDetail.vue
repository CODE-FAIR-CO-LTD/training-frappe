<script setup lang="ts">
/**
 * Work Order Detail — useDoc() for the document, call() for the workflow actions.
 *
 * Which buttons are shown depends on the status and the user's role. The server decides
 * again for every action (permissions, workflow transitions, controller rules), so a
 * hidden button is a convenience, not security.
 */
import { Button, Combobox, LoadingText, dialog, toast, useCall, useDoc } from 'frappe-ui'
import { computed, ref } from 'vue'
import { assignTechnician, startMaintenance } from '@/api/maintenance'
import CompleteWorkOrderDialog from '@/components/CompleteWorkOrderDialog.vue'
import ErrorState from '@/components/ErrorState.vue'
import PageTitle from '@/components/PageTitle.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useSession } from '@/composables/useSession'
import type { WorkOrder } from '@/types'
import { errorMessage, formatCurrency, formatDate } from '@/utils'

const props = defineProps<{ name: string }>()
const { isManager, isTechnician, user } = useSession()

const workOrder = useDoc<WorkOrder>({ doctype: 'Maintenance Work Order', name: () => props.name })
const wo = computed(() => workOrder.doc)

// ---- assign (managers): technicians come from a small GET API, because managers have
// no read permission on User (see factory_training/api/maintenance_work_order.py).
const technicians = useCall<Array<{ name: string; full_name: string }>>({
	url: '/api/v2/method/factory_training.api.maintenance_work_order.get_technicians',
	immediate: false,
})
const technicianOptions = computed(() =>
	(technicians.data ?? []).map((t) => ({ label: t.full_name || t.name, value: t.name })),
)
const selectedTechnician = ref('')
const assigning = ref(false)

const canAssign = computed(() => isManager.value && ['Draft', 'Open'].includes(wo.value?.status ?? ''))
const canStart = computed(
	() =>
		wo.value?.status === 'Open' &&
		(isManager.value || (isTechnician.value && wo.value?.assigned_technician === user.value)),
)
const canComplete = computed(
	() =>
		wo.value?.status === 'In Progress' &&
		(isManager.value || (isTechnician.value && wo.value?.assigned_technician === user.value)),
)
const showComplete = ref(false)

if (isManager.value) technicians.fetch()

async function assign() {
	if (!selectedTechnician.value) return
	assigning.value = true
	try {
		const result = await assignTechnician(props.name, selectedTechnician.value)
		toast.success(result.status === 'Open' ? 'มอบหมายและปล่อยงานให้ช่างแล้ว' : 'มอบหมายช่างแล้ว')
		workOrder.reload()
	} catch (e) {
		toast.error(errorMessage(e))
	} finally {
		assigning.value = false
	}
}

function start() {
	dialog.confirm({
		title: 'เริ่มงานซ่อม?',
		message: 'ระบบจะบันทึกเวลาเริ่มงาน และเปลี่ยนสถานะเครื่องจักรเป็น Under Maintenance',
		confirmLabel: 'เริ่มงาน',
		async onConfirm() {
			try {
				await startMaintenance(props.name)
			} catch (e) {
				throw new Error(errorMessage(e))
			}
			toast.success('เริ่มงานแล้ว')
			workOrder.reload()
		},
	})
}
</script>

<template>
	<ErrorState v-if="workOrder.error" :error="workOrder.error" @retry="workOrder.reload()" />
	<LoadingText v-else-if="!wo" />

	<template v-else>
		<PageTitle :title="wo.name" :subtitle="`${wo.machine_name} (${wo.machine}) · ${wo.maintenance_type}`">
			<template #actions>
				<StatusBadge :status="wo.status" />
				<Button v-if="canStart" variant="solid" icon-left="lucide-play" label="เริ่มงาน" @click="start" />
				<Button
					v-if="canComplete"
					variant="solid"
					theme="green"
					icon-left="lucide-circle-check"
					label="ปิดงาน"
					@click="showComplete = true"
				/>
				<Button :href="`/app/maintenance-work-order/${wo.name}`" label="เปิดใน Desk" />
			</template>
		</PageTitle>

		<div v-if="canAssign" class="mb-6 flex flex-wrap items-end gap-2 rounded-lg border border-outline-gray-2 p-4">
			<Combobox
				v-model="selectedTechnician"
				:options="technicianOptions"
				:loading="technicians.loading"
				label="มอบหมายช่าง"
				placeholder="เลือกช่างซ่อมบำรุง"
				class="w-72"
			/>
			<Button variant="solid" label="มอบหมาย" :loading="assigning" :disabled="!selectedTechnician" @click="assign" />
			<span class="text-sm text-ink-gray-5">ปัจจุบัน: {{ wo.technician_name || 'ยังไม่มอบหมาย' }}</span>
		</div>

		<div class="grid gap-4 rounded-lg border border-outline-gray-2 p-4 md:grid-cols-3">
			<div><div class="text-sm text-ink-gray-5">คำขอซ่อม</div>{{ wo.maintenance_request || '— (Preventive)' }}</div>
			<div><div class="text-sm text-ink-gray-5">ช่างที่รับผิดชอบ</div>{{ wo.technician_name || '—' }}</div>
			<div>
				<div class="text-sm text-ink-gray-5">วางแผน</div>
				{{ formatDate(wo.planned_start_date) }} – {{ formatDate(wo.planned_end_date) }}
			</div>
			<div><div class="text-sm text-ink-gray-5">เริ่มจริง</div>{{ formatDate(wo.actual_start_date) }}</div>
			<div><div class="text-sm text-ink-gray-5">เสร็จจริง</div>{{ formatDate(wo.actual_end_date) }}</div>
			<div><div class="text-sm text-ink-gray-5">ชั่วโมงทำงาน</div>{{ wo.labor_hours || 0 }}</div>
		</div>

		<div v-if="wo.work_description" class="mt-4">
			<div class="text-sm font-medium text-ink-gray-7">รายละเอียดงาน</div>
			<p class="whitespace-pre-line text-base">{{ wo.work_description }}</p>
		</div>
		<div v-if="wo.findings || wo.solution" class="mt-4 grid gap-4 md:grid-cols-2">
			<div>
				<div class="text-sm font-medium text-ink-gray-7">สิ่งที่ตรวจพบ</div>
				<p class="whitespace-pre-line text-base">{{ wo.findings }}</p>
			</div>
			<div>
				<div class="text-sm font-medium text-ink-gray-7">วิธีแก้ไข</div>
				<p class="whitespace-pre-line text-base">{{ wo.solution }}</p>
			</div>
		</div>

		<h2 class="mb-2 mt-6 text-lg font-semibold">อะไหล่ที่ใช้</h2>
		<p v-if="!wo.parts?.length" class="text-base text-ink-gray-5">ยังไม่มีการบันทึกอะไหล่</p>
		<table v-else class="w-full text-left text-base">
			<thead class="text-sm text-ink-gray-6">
				<tr>
					<th class="py-1">อะไหล่</th>
					<th class="py-1 text-right">จำนวน</th>
					<th class="py-1 text-right">ราคาต่อหน่วย</th>
					<th class="py-1 text-right">รวม</th>
				</tr>
			</thead>
			<tbody class="divide-y divide-outline-gray-1">
				<tr v-for="row in wo.parts" :key="row.name">
					<td class="py-1">{{ row.part_name }} <span class="text-ink-gray-5">({{ row.spare_part }})</span></td>
					<td class="py-1 text-right">{{ row.quantity }} {{ row.unit_of_measure }}</td>
					<td class="py-1 text-right">{{ formatCurrency(row.unit_cost) }}</td>
					<td class="py-1 text-right">{{ formatCurrency(row.amount) }}</td>
				</tr>
			</tbody>
		</table>

		<div class="mt-6 ml-auto w-72 space-y-1 rounded-lg bg-surface-gray-1 p-4 text-base">
			<div class="flex justify-between"><span>ค่าแรง</span><span>{{ formatCurrency(wo.total_labor_cost) }}</span></div>
			<div class="flex justify-between"><span>ค่าอะไหล่</span><span>{{ formatCurrency(wo.total_parts_cost) }}</span></div>
			<div class="flex justify-between border-t border-outline-gray-2 pt-1 font-semibold">
				<span>รวม</span><span>{{ formatCurrency(wo.total_cost) }}</span>
			</div>
		</div>

		<CompleteWorkOrderDialog
			v-if="showComplete"
			v-model:open="showComplete"
			:work-order="wo"
			@completed="workOrder.reload()"
		/>
	</template>
</template>
