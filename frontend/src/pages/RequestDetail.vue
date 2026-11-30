<script setup lang="ts">
/**
 * EX22 reference solution — Maintenance Request detail (/requests/:name).
 * useDoc for the document; ReviewPanel (props + emits) for the actions.
 */
import { LoadingText, useDoc } from 'frappe-ui'
import { computed } from 'vue'
import ErrorState from '@/components/ErrorState.vue'
import PageTitle from '@/components/PageTitle.vue'
import ReviewPanel from '@/components/ReviewPanel.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import { useSession } from '@/composables/useSession'
import type { MaintenanceRequest } from '@/types'
import { formatDate } from '@/utils'

const props = defineProps<{ name: string }>()
const { isManager, user } = useSession()

const request = useDoc<MaintenanceRequest>({ doctype: 'Maintenance Request', name: () => props.name })

// UX only: managers who did not request it themselves. The server enforces the same rule.
const canReview = computed(() => isManager.value && request.doc?.requested_by !== user.value)
</script>

<template>
	<ErrorState v-if="request.error" :error="request.error" @retry="request.reload()" />
	<LoadingText v-else-if="!request.doc" />
	<template v-else>
		<PageTitle :title="request.doc.name" :subtitle="`${request.doc.machine_name} (${request.doc.machine})`">
			<template #actions>
				<StatusBadge :status="request.doc.status" />
				<StatusBadge :status="request.doc.priority" />
			</template>
		</PageTitle>

		<div class="grid gap-6 md:grid-cols-3">
			<div class="space-y-3 md:col-span-2">
				<div class="grid grid-cols-2 gap-4 rounded-lg border border-outline-gray-2 p-4">
					<div><div class="text-sm text-ink-gray-5">วันที่แจ้ง</div>{{ formatDate(request.doc.request_date) }}</div>
					<div><div class="text-sm text-ink-gray-5">ผู้แจ้ง</div>{{ request.doc.requested_by }}</div>
				</div>
				<div>
					<div class="text-sm font-medium text-ink-gray-7">อาการ / ปัญหา</div>
					<p class="whitespace-pre-line text-base">{{ request.doc.problem_description }}</p>
				</div>
			</div>
			<ReviewPanel :request="request.doc" :can-review="canReview" @reviewed="request.reload()" />
		</div>
	</template>
</template>
