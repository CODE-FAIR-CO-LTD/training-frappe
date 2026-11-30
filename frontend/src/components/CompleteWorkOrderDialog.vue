<script setup lang="ts">
/**
 * Completion form for a work order (props + emits + form handling).
 *
 * Props:  `workOrder` — the document to complete.
 * Model:  `open` (v-model:open) — whether the dialog is shown.
 * Emits:  `completed` — after the server confirmed; the parent reloads its data.
 *
 * Parts are chosen from active spare parts (useList). Unit costs are NOT sent: the server
 * always takes them from the Spare Part master (see maintenance_cost_service.py).
 */
import { Button, Dialog, ErrorMessage, FormControl, toast, useList } from 'frappe-ui'
import { computed, reactive, ref } from 'vue'
import { completeMaintenance } from '@/api/maintenance'
import type { SparePart, WorkOrder } from '@/types'
import { errorMessage, formatCurrency } from '@/utils'

const props = defineProps<{ workOrder: WorkOrder }>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ completed: [] }>()

const form = reactive({
	findings: props.workOrder.findings ?? '',
	solution: props.workOrder.solution ?? '',
	labor_hours: props.workOrder.labor_hours || 1,
	parts: [] as Array<{ spare_part: string; quantity: number }>,
})
const touched = ref(false)
const saving = ref(false)
const serverError = ref('')

const spareParts = useList<SparePart>({
	doctype: 'Spare Part',
	fields: ['name', 'part_name', 'unit_of_measure', 'standard_cost'],
	filters: { is_active: 1 },
	orderBy: 'part_name asc',
	limit: 500,
})
const partOptions = computed(() =>
	(spareParts.data ?? []).map((p) => ({ label: `${p.part_name} (${p.name})`, value: p.name })),
)
const partsById = computed(() => Object.fromEntries((spareParts.data ?? []).map((p) => [p.name, p])))

// Estimate only (labor is priced on the server with the work order's labor rate).
const estimatedPartsCost = computed(() =>
	form.parts.reduce((sum, row) => sum + (partsById.value[row.spare_part]?.standard_cost ?? 0) * (row.quantity || 0), 0),
)

const errors = computed(() => ({
	findings: form.findings.trim() ? '' : 'กรุณาระบุสิ่งที่ตรวจพบ',
	solution: form.solution.trim() ? '' : 'กรุณาระบุวิธีแก้ไข',
	labor_hours: Number(form.labor_hours) > 0 ? '' : 'ชั่วโมงทำงานต้องมากกว่า 0',
	parts: form.parts.every((row) => row.spare_part && Number(row.quantity) > 0)
		? ''
		: 'ทุกแถวต้องเลือกอะไหล่และจำนวนมากกว่า 0',
}))
const isValid = computed(() => Object.values(errors.value).every((message) => !message))

function addRow() {
	form.parts.push({ spare_part: '', quantity: 1 })
}

async function submit() {
	touched.value = true
	serverError.value = ''
	if (!isValid.value) return

	saving.value = true
	try {
		await completeMaintenance({
			work_order: props.workOrder.name,
			findings: form.findings.trim(),
			solution: form.solution.trim(),
			labor_hours: Number(form.labor_hours),
			parts: form.parts.map((row) => ({ spare_part: row.spare_part, quantity: Number(row.quantity) })),
		})
		toast.success(`ปิดงาน ${props.workOrder.name} แล้ว`)
		open.value = false
		emit('completed')
	} catch (e) {
		serverError.value = errorMessage(e)
	} finally {
		saving.value = false
	}
}
</script>

<template>
	<Dialog v-model:open="open" :title="`ปิดงาน ${workOrder.name}`" size="2xl">
		<form class="space-y-4" @submit.prevent="submit">
			<FormControl
				v-model="form.findings"
				type="textarea"
				label="สิ่งที่ตรวจพบ (Findings)"
				:rows="3"
				:error="touched ? errors.findings : ''"
				required
			/>
			<FormControl
				v-model="form.solution"
				type="textarea"
				label="วิธีแก้ไข (Solution)"
				:rows="3"
				:error="touched ? errors.solution : ''"
				required
			/>
			<FormControl
				v-model.number="form.labor_hours"
				type="number"
				label="ชั่วโมงทำงาน"
				:error="touched ? errors.labor_hours : ''"
				required
			/>

			<div>
				<div class="mb-2 flex items-center justify-between">
					<span class="text-sm font-medium text-ink-gray-7">อะไหล่ที่ใช้เพิ่ม</span>
					<Button size="sm" icon-left="lucide-plus" label="เพิ่มแถว" @click="addRow" />
				</div>
				<div v-for="(row, index) in form.parts" :key="index" class="mb-2 flex items-center gap-2">
					<FormControl v-model="row.spare_part" type="select" :options="partOptions" placeholder="เลือกอะไหล่" class="flex-1" />
					<FormControl v-model.number="row.quantity" type="number" class="w-28" />
					<span class="w-12 text-sm text-ink-gray-5">{{ partsById[row.spare_part]?.unit_of_measure }}</span>
					<Button icon="lucide-trash-2" variant="ghost" tooltip="ลบแถว" @click="form.parts.splice(index, 1)" />
				</div>
				<p v-if="touched && errors.parts" class="text-sm text-ink-red-4">{{ errors.parts }}</p>
				<p v-if="form.parts.length" class="text-sm text-ink-gray-5">
					ประมาณการค่าอะไหล่: {{ formatCurrency(estimatedPartsCost) }} (ราคาจริงคำนวณที่เซิร์ฟเวอร์)
				</p>
			</div>

			<ErrorMessage :message="serverError" />

			<div class="flex justify-end gap-2">
				<Button label="ยกเลิก" @click="open = false" />
				<Button type="submit" variant="solid" theme="green" label="ปิดงาน" :loading="saving" />
			</div>
		</form>
	</Dialog>
</template>
