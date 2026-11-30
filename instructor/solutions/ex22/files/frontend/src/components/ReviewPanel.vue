<script setup lang="ts">
/**
 * EX22 reference solution — review actions for one Maintenance Request.
 *
 * Props:  request (the document), canReview (computed by the parent from roles + ownership)
 * Emits:  reviewed — after any successful action; the parent reloads its useDoc.
 *
 * The component only offers actions; the server decides (workflow roles, self-approval,
 * "reject needs a comment" rule in before_submit).
 */
import { Button, ErrorMessage, FormControl, toast } from 'frappe-ui'
import { ref } from 'vue'
import { approveRequest, createWorkOrder, rejectRequest } from '@/api/maintenance'
import { router } from '@/router'
import type { MaintenanceRequest } from '@/types'
import { errorMessage } from '@/utils'

const props = defineProps<{ request: MaintenanceRequest; canReview: boolean }>()
const emit = defineEmits<{ reviewed: [] }>()

const comment = ref('')
const busy = ref<'approve' | 'reject' | 'work-order' | null>(null)
const error = ref('')

async function run(action: 'approve' | 'reject' | 'work-order') {
	error.value = ''
	if (action === 'reject' && !comment.value.trim()) {
		error.value = 'กรุณาระบุเหตุผลที่ไม่อนุมัติ'
		return
	}
	busy.value = action
	try {
		if (action === 'approve') {
			await approveRequest(props.request.name, comment.value.trim() || undefined)
			toast.success(`อนุมัติ ${props.request.name} แล้ว`)
		} else if (action === 'reject') {
			await rejectRequest(props.request.name, comment.value.trim())
			toast.success(`ไม่อนุมัติ ${props.request.name}`)
		} else {
			const wo = await createWorkOrder({ maintenance_request: props.request.name })
			toast.success(wo.changed ? `สร้าง ${wo.name} แล้ว` : `มี ${wo.name} อยู่แล้ว`)
			router.push(`/work-orders/${wo.name}`)
			return
		}
		comment.value = ''
		emit('reviewed')
	} catch (e) {
		error.value = errorMessage(e)
	} finally {
		busy.value = null
	}
}
</script>

<template>
	<section class="rounded-lg border border-outline-gray-2 p-4">
		<h2 class="mb-3 text-lg font-semibold">การพิจารณา</h2>

		<template v-if="request.status === 'Open' && canReview">
			<FormControl v-model="comment" type="textarea" label="ความเห็น (จำเป็นเมื่อไม่อนุมัติ)" :rows="3" />
			<div class="mt-3 flex gap-2">
				<Button theme="green" variant="solid" label="อนุมัติ" :loading="busy === 'approve'" @click="run('approve')" />
				<Button theme="red" variant="outline" label="ไม่อนุมัติ" :loading="busy === 'reject'" @click="run('reject')" />
			</div>
		</template>
		<p v-else-if="request.status === 'Open'" class="text-base text-ink-gray-6">รอผู้จัดการซ่อมบำรุงพิจารณา</p>

		<div v-if="request.reviewed_by" class="text-base">
			<div class="text-sm text-ink-gray-5">พิจารณาโดย</div>
			{{ request.reviewed_by }}
			<p v-if="request.review_comment" class="mt-2 whitespace-pre-line">{{ request.review_comment }}</p>
		</div>

		<Button
			v-if="request.status === 'Approved' && canReview"
			class="mt-3"
			icon-left="lucide-wrench"
			label="สร้าง / เปิดใบสั่งงาน"
			:loading="busy === 'work-order'"
			@click="run('work-order')"
		/>

		<ErrorMessage class="mt-2" :message="error" />
	</section>
</template>
