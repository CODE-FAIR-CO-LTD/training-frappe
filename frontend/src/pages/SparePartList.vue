<script setup lang="ts">
/**
 * Spare Part List — useList() for the list, useNewDoc() for "create a new document".
 *
 * useNewDoc(doctype, initialValues) gives a reactive `doc` to bind form inputs to and a
 * `submit()` that POSTs it to /api/v2/document/Spare Part. Validation happens on the
 * server (unique part_code, non-negative cost, code format) — the error comes back in
 * `newPart.error` and is shown as-is. We do not duplicate those rules in the browser.
 */
import { Button, Dialog, ErrorMessage, FormControl, LoadingText, toast, useList, useNewDoc } from 'frappe-ui'
import { computed, ref } from 'vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadMore from '@/components/LoadMore.vue'
import PageTitle from '@/components/PageTitle.vue'
import { useSession } from '@/composables/useSession'
import { resetOnFilterChange } from '@/composables/useListFilters'
import type { SparePart } from '@/types'
import { errorMessage, formatCurrency } from '@/utils'

const { isManager } = useSession()

const search = ref('')
const activeOnly = ref(true)
const filters = computed(() => ({
	part_name: ['like', search.value] as [string, string],
	is_active: activeOnly.value ? 1 : undefined,
}))

const parts = useList<SparePart>({
	doctype: 'Spare Part',
	fields: ['name', 'part_name', 'unit_of_measure', 'standard_cost', 'is_active'],
	filters: () => filters.value,
	orderBy: 'part_name asc',
	limit: 20,
})
resetOnFilterChange(parts, filters)

// ---- create a spare part (managers only; the server enforces this too)
const showNew = ref(false)
const newPart = useNewDoc<SparePart & { part_code: string }>('Spare Part', {
	part_code: '',
	part_name: '',
	unit_of_measure: 'Pcs',
	standard_cost: 0,
	is_active: 1,
})
const uomOptions = ['Pcs', 'Set', 'Box', 'Kg', 'Litre', 'Metre']

async function createPart() {
	try {
		const created = await newPart.submit()
		toast.success(`สร้างอะไหล่ ${created.name} แล้ว`)
		showNew.value = false
		Object.assign(newPart.doc, { part_code: '', part_name: '', standard_cost: 0 })
		parts.reload()
	} catch {
		// newPart.error holds the server message; the template shows it.
	}
}
</script>

<template>
	<PageTitle title="อะไหล่" subtitle="ราคามาตรฐานใช้คำนวณต้นทุนงานซ่อม (ไม่ใช่ระบบสต็อก)">
		<template #actions>
			<Button v-if="isManager" variant="solid" icon-left="lucide-plus" label="เพิ่มอะไหล่" @click="showNew = true" />
		</template>
	</PageTitle>

	<div class="mb-4 flex flex-wrap items-center gap-4">
		<FormControl v-model="search" type="text" placeholder="ค้นหาชื่ออะไหล่..." class="w-64" />
		<FormControl v-model="activeOnly" type="checkbox" label="เฉพาะที่ใช้งานอยู่" />
	</div>

	<ErrorState v-if="parts.error" :error="parts.error" @retry="parts.reload()" />
	<LoadingText v-else-if="!parts.data" />
	<EmptyState v-else-if="!parts.data.length" icon="lucide-package" title="ไม่พบอะไหล่" />
	<template v-else>
		<div class="overflow-hidden rounded-lg border border-outline-gray-2">
			<table class="w-full text-left text-base">
				<thead class="bg-surface-gray-1 text-sm text-ink-gray-6">
					<tr>
						<th class="px-4 py-2 font-medium">รหัส</th>
						<th class="px-4 py-2 font-medium">ชื่ออะไหล่</th>
						<th class="px-4 py-2 font-medium">หน่วย</th>
						<th class="px-4 py-2 text-right font-medium">ราคามาตรฐาน</th>
						<th class="px-4 py-2 font-medium">สถานะ</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-outline-gray-1">
					<tr v-for="p in parts.data" :key="p.name">
						<td class="px-4 py-2 font-medium">{{ p.name }}</td>
						<td class="px-4 py-2">{{ p.part_name }}</td>
						<td class="px-4 py-2 text-ink-gray-6">{{ p.unit_of_measure }}</td>
						<td class="px-4 py-2 text-right">{{ formatCurrency(p.standard_cost) }}</td>
						<td class="px-4 py-2 text-sm">{{ p.is_active ? 'ใช้งาน' : 'เลิกใช้' }}</td>
					</tr>
				</tbody>
			</table>
		</div>
		<LoadMore :count="parts.data.length" :has-next-page="parts.hasNextPage" :loading="parts.loading" @more="parts.next()" />
	</template>

	<Dialog v-model:open="showNew" title="เพิ่มอะไหล่">
		<form class="space-y-3" @submit.prevent="createPart">
			<FormControl v-model="newPart.doc.part_code" label="รหัสอะไหล่" placeholder="เช่น BRG-6205" required />
			<FormControl v-model="newPart.doc.part_name" label="ชื่ออะไหล่" required />
			<FormControl v-model="newPart.doc.unit_of_measure" type="select" label="หน่วย" :options="uomOptions" />
			<FormControl v-model.number="newPart.doc.standard_cost" type="number" label="ราคามาตรฐาน (บาท)" />
			<ErrorMessage :message="errorMessage(newPart.error)" />
			<div class="flex justify-end gap-2 pt-2">
				<Button label="ยกเลิก" @click="showNew = false" />
				<Button type="submit" variant="solid" label="บันทึก" :loading="newPart.loading" />
			</div>
		</form>
	</Dialog>
</template>
