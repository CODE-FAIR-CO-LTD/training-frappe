<script setup lang="ts">
/**
 * Maintenance Reports — the Script Reports live in Frappe (Desk). This page shows two of
 * them inline by calling Frappe's own report runner, frappe.desk.query_report.run, and
 * links to all five reports in Desk.
 *
 * The report runner checks the report's roles: users without access get a
 * PermissionError, which ErrorState shows as "no permission".
 */
import { LoadingText, useCall } from 'frappe-ui'
import { computed, ref } from 'vue'
import ErrorState from '@/components/ErrorState.vue'
import PageTitle from '@/components/PageTitle.vue'
import { formatCurrency } from '@/utils'

interface ReportResult<Row> {
	result: Row[]
	columns: Array<{ fieldname: string; label: string }>
}
interface CostRow {
	machine: string
	machine_name: string
	machine_category: string
	work_orders: number
	labor_cost: number
	parts_cost: number
	total_cost: number
}
interface WorkloadRow {
	assigned_technician: string
	technician_name: string
	open: number
	in_progress: number
	completed: number
	total: number
	labor_hours: number
}

const year = new Date().getFullYear()
const fromDate = ref(`${year}-01-01`)

type ReportParams = { report_name: string; filters: string }

function runReport<Row>(reportName: string, filters: () => Record<string, string>) {
	// useCall<Response, Params>: the second type parameter describes `params`.
	return useCall<ReportResult<Row>, ReportParams>({
		url: '/api/v2/method/frappe.desk.query_report.run',
		params: () => ({ report_name: reportName, filters: JSON.stringify(filters()) }),
		refetch: true,
	})
}

const cost = runReport<CostRow>('Maintenance Cost by Machine', () => ({ from_date: fromDate.value }))
const workload = runReport<WorkloadRow>('Technician Workload Report', () => ({ from_date: fromDate.value }))

// add_total_row = 1 appends a totals row (an array, not an object) — skip it here.
const costRows = computed(() => (cost.data?.result ?? []).filter((row) => !Array.isArray(row) && row.machine))

const deskReports = [
	'Maintenance Request Summary',
	'Work Order Status Report',
	'Machine Maintenance History',
	'Maintenance Cost by Machine',
	'Technician Workload Report',
]
</script>

<template>
	<PageTitle title="รายงานซ่อมบำรุง" :subtitle="`ข้อมูลตั้งแต่ ${fromDate}`" />

	<section class="mb-8">
		<h2 class="mb-3 text-lg font-semibold">ค่าซ่อมตามเครื่องจักร</h2>
		<ErrorState v-if="cost.error" :error="cost.error" @retry="cost.reload()" />
		<LoadingText v-else-if="!cost.data" />
		<p v-else-if="!costRows.length" class="text-base text-ink-gray-5">ยังไม่มีงานที่ปิดแล้ว</p>
		<table v-else class="w-full text-left text-base">
			<thead class="text-sm text-ink-gray-6">
				<tr>
					<th class="py-1">เครื่องจักร</th>
					<th class="py-1 text-right">ใบสั่งงาน</th>
					<th class="py-1 text-right">ค่าแรง</th>
					<th class="py-1 text-right">ค่าอะไหล่</th>
					<th class="py-1 text-right">รวม</th>
				</tr>
			</thead>
			<tbody class="divide-y divide-outline-gray-1">
				<tr v-for="row in costRows" :key="row.machine">
					<td class="py-1">{{ row.machine_name }} <span class="text-ink-gray-5">({{ row.machine }})</span></td>
					<td class="py-1 text-right">{{ row.work_orders }}</td>
					<td class="py-1 text-right">{{ formatCurrency(row.labor_cost) }}</td>
					<td class="py-1 text-right">{{ formatCurrency(row.parts_cost) }}</td>
					<td class="py-1 text-right font-medium">{{ formatCurrency(row.total_cost) }}</td>
				</tr>
			</tbody>
		</table>
	</section>

	<section class="mb-8">
		<h2 class="mb-3 text-lg font-semibold">ภาระงานของช่าง</h2>
		<ErrorState v-if="workload.error" :error="workload.error" @retry="workload.reload()" />
		<LoadingText v-else-if="!workload.data" />
		<table v-else class="w-full text-left text-base">
			<thead class="text-sm text-ink-gray-6">
				<tr>
					<th class="py-1">ช่าง</th>
					<th class="py-1 text-right">รอเริ่ม</th>
					<th class="py-1 text-right">กำลังทำ</th>
					<th class="py-1 text-right">เสร็จ</th>
					<th class="py-1 text-right">ชั่วโมง</th>
				</tr>
			</thead>
			<tbody class="divide-y divide-outline-gray-1">
				<tr v-for="row in workload.data.result" :key="row.assigned_technician">
					<td class="py-1">{{ row.technician_name || row.assigned_technician }}</td>
					<td class="py-1 text-right">{{ row.open }}</td>
					<td class="py-1 text-right">{{ row.in_progress }}</td>
					<td class="py-1 text-right">{{ row.completed }}</td>
					<td class="py-1 text-right">{{ row.labor_hours }}</td>
				</tr>
			</tbody>
		</table>
	</section>

	<section>
		<h2 class="mb-3 text-lg font-semibold">รายงานทั้งหมดใน Desk</h2>
		<ul class="list-inside list-disc space-y-1 text-base">
			<li v-for="report in deskReports" :key="report">
				<a :href="`/app/query-report/${encodeURIComponent(report)}`" class="hover:underline">{{ report }}</a>
			</li>
		</ul>
	</section>
</template>
