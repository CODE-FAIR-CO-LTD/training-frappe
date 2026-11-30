<script setup lang="ts">
/**
 * Machine List — demonstrates useList() with reactive filters, ordering and "load more".
 *
 * useList calls Frappe's REST API (GET /api/v2/document/Machine). Permissions are applied
 * by the server: a user restricted to one Factory Location (User Permission) only gets
 * the machines of that location — no extra code here.
 */
import { Button, FormControl, LoadingText, useList } from 'frappe-ui'
import { computed, ref } from 'vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import LoadMore from '@/components/LoadMore.vue'
import PageTitle from '@/components/PageTitle.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { resetOnFilterChange } from '@/composables/useListFilters'
import type { Machine } from '@/types'
import { formatDate } from '@/utils'

const search = ref('')
const status = ref('')

// A getter: useList re-reads it whenever `search` or `status` changes and refetches.
// Empty values are skipped (a 'like' with '' is dropped by frappe-ui; undefined keys vanish).
const filters = computed(() => ({
	machine_name: ['like', search.value] as [string, string],
	status: status.value || undefined,
}))

const machines = useList<Machine>({
	doctype: 'Machine',
	fields: ['name', 'machine_name', 'machine_category', 'location', 'status', 'next_maintenance_date'],
	filters: () => filters.value,
	orderBy: 'machine_name asc',
	limit: 20,
})
resetOnFilterChange(machines, filters)

const statusOptions = [
	{ label: 'ทุกสถานะ', value: '' },
	{ label: 'Active', value: 'Active' },
	{ label: 'Under Maintenance', value: 'Under Maintenance' },
	{ label: 'Inactive', value: 'Inactive' },
	{ label: 'Retired', value: 'Retired' },
]
</script>

<template>
	<PageTitle title="เครื่องจักร" subtitle="ข้อมูลหลักของเครื่องจักรในโรงงาน" />

	<div class="mb-4 flex flex-wrap gap-3">
		<FormControl v-model="search" type="text" placeholder="ค้นหาชื่อเครื่องจักร..." class="w-64" />
		<FormControl v-model="status" type="select" :options="statusOptions" class="w-48" />
	</div>

	<ErrorState v-if="machines.error" :error="machines.error" @retry="machines.reload()" />
	<LoadingText v-else-if="!machines.data" />
	<EmptyState v-else-if="!machines.data.length" title="ไม่พบเครื่องจักร" message="ลองเปลี่ยนคำค้นหาหรือตัวกรองสถานะ">
		<Button label="ล้างตัวกรอง" @click="(search = ''), (status = '')" />
	</EmptyState>

	<template v-else>
		<div class="overflow-hidden rounded-lg border border-outline-gray-2">
			<table class="w-full text-left text-base">
				<thead class="bg-surface-gray-1 text-sm text-ink-gray-6">
					<tr>
						<th class="px-4 py-2 font-medium">รหัส</th>
						<th class="px-4 py-2 font-medium">ชื่อเครื่องจักร</th>
						<th class="px-4 py-2 font-medium">ประเภท</th>
						<th class="px-4 py-2 font-medium">ที่ตั้ง</th>
						<th class="px-4 py-2 font-medium">บำรุงรักษาครั้งถัดไป</th>
						<th class="px-4 py-2 font-medium">สถานะ</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-outline-gray-1">
					<tr v-for="m in machines.data" :key="m.name" class="hover:bg-surface-gray-1">
						<td class="px-4 py-2">
							<RouterLink :to="`/machines/${m.name}`" class="font-medium hover:underline">{{ m.name }}</RouterLink>
						</td>
						<td class="px-4 py-2">{{ m.machine_name }}</td>
						<td class="px-4 py-2 text-ink-gray-6">{{ m.machine_category }}</td>
						<td class="px-4 py-2 text-ink-gray-6">{{ m.location }}</td>
						<td class="px-4 py-2">{{ formatDate(m.next_maintenance_date) }}</td>
						<td class="px-4 py-2"><StatusBadge :status="m.status" /></td>
					</tr>
				</tbody>
			</table>
		</div>
		<LoadMore
			:count="machines.data.length"
			:has-next-page="machines.hasNextPage"
			:loading="machines.loading"
			@more="machines.next()"
		/>
	</template>
</template>
