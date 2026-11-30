<script setup lang="ts">
/**
 * Shows a failed request and offers to retry.
 * Props: `error` (any error object). Emits: `retry` — the parent decides what to reload.
 */
import { Alert, Button } from 'frappe-ui'
import { computed } from 'vue'
import { errorMessage } from '@/utils'

const props = defineProps<{ error: unknown }>()
const emit = defineEmits<{ retry: [] }>()

const message = computed(() => errorMessage(props.error))
const isPermission = computed(() => /permission|not permitted|403/i.test(message.value))
</script>

<template>
	<Alert
		theme="red"
		:title="isPermission ? 'คุณไม่มีสิทธิ์ดูข้อมูลนี้' : 'โหลดข้อมูลไม่สำเร็จ'"
		:description="message"
	>
		<template #actions>
			<Button v-if="!isPermission" label="ลองใหม่" @click="emit('retry')" />
		</template>
	</Alert>
</template>
