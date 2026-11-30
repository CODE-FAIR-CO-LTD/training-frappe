<script setup lang="ts">
/**
 * Create Maintenance Request — a form with client-side checks and a custom API call.
 *
 * Why call() (create_request) instead of useNewDoc()? Creating a request is a business
 * action: the server inserts the document AND runs the "Send for Review" workflow
 * transition in one transaction. The generic insert would only create a Draft.
 *
 * Client-side validation here is for fast feedback only. The same rules (and more:
 * duplicates, retired machines, permissions) are enforced by the server and its
 * message is shown if they fail.
 */
import { Button, Combobox, ErrorMessage, FormControl, toast, useList } from 'frappe-ui'
import { computed, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { createRequest } from '@/api/maintenance'
import PageTitle from '@/components/PageTitle.vue'
import { router } from '@/router'
import type { Machine, Priority } from '@/types'
import { errorMessage } from '@/utils'

const route = useRoute()

const form = reactive({
	machine: (route.query.machine as string) || '',
	priority: 'Medium' as Priority,
	problem_description: '',
	send_for_review: true,
})
const touched = ref(false)
const serverError = ref('')
const saving = ref(false)

// Only machines that can receive requests. The server checks this again.
const machines = useList<Machine>({
	doctype: 'Machine',
	fields: ['name', 'machine_name', 'location'],
	filters: { status: ['not in', ['Retired', 'Inactive']] },
	orderBy: 'machine_name asc',
	limit: 500,
})
const machineOptions = computed(() =>
	(machines.data ?? []).map((m) => ({ label: `${m.machine_name} (${m.name})`, value: m.name })),
)

const priorityOptions: Priority[] = ['Low', 'Medium', 'High', 'Urgent']

const errors = computed(() => ({
	machine: form.machine ? '' : 'กรุณาเลือกเครื่องจักร',
	problem_description:
		form.problem_description.trim().length >= 10 ? '' : 'อธิบายปัญหาอย่างน้อย 10 ตัวอักษร',
}))
const isValid = computed(() => !errors.value.machine && !errors.value.problem_description)

async function submit() {
	touched.value = true
	serverError.value = ''
	if (!isValid.value) return

	saving.value = true
	try {
		const request = await createRequest({ ...form, problem_description: form.problem_description.trim() })
		toast.success(`ส่งคำขอ ${request.name} แล้ว (สถานะ ${request.status})`)
		router.push('/requests')
	} catch (e) {
		serverError.value = errorMessage(e)
	} finally {
		saving.value = false
	}
}
</script>

<template>
	<PageTitle title="แจ้งปัญหาเครื่องจักร" subtitle="คำขอจะถูกส่งให้ผู้จัดการซ่อมบำรุงพิจารณา" />

	<form class="max-w-xl space-y-4" @submit.prevent="submit">
		<Combobox
			v-model="form.machine"
			:options="machineOptions"
			:loading="machines.loading"
			label="เครื่องจักร"
			placeholder="เลือกเครื่องจักร"
			:error="touched ? errors.machine : ''"
			required
		/>
		<FormControl v-model="form.priority" type="select" label="ความเร่งด่วน" :options="priorityOptions" />
		<FormControl
			v-model="form.problem_description"
			type="textarea"
			label="อาการ / ปัญหาที่พบ"
			:rows="5"
			placeholder="เช่น มีเสียงดังผิดปกติเมื่อรอบเกิน 1,500 rpm"
			:error="touched ? errors.problem_description : ''"
			required
		/>
		<FormControl v-model="form.send_for_review" type="checkbox" label="ส่งให้พิจารณาทันที (ไม่ติ๊ก = บันทึกเป็นร่าง)" />

		<ErrorMessage :message="serverError" />

		<div class="flex gap-2">
			<Button type="submit" variant="solid" label="ส่งคำขอ" :loading="saving" />
			<Button label="ยกเลิก" route="/requests" />
		</div>
	</form>
</template>
