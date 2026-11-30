<script setup lang="ts">
/**
 * "Load more" button for useList(). useList pages by APPENDING rows: list.next() fetches
 * the next `limit` rows and adds them to list.data.
 */
import { Button } from 'frappe-ui'

defineProps<{ hasNextPage: boolean; loading: boolean; count: number }>()
const emit = defineEmits<{ more: [] }>()
</script>

<template>
	<div class="mt-4 flex items-center justify-between text-sm text-ink-gray-6">
		<span>แสดง {{ count }} รายการ</span>
		<Button v-if="hasNextPage" label="โหลดเพิ่ม" :loading="loading" @click="emit('more')" />
	</div>
</template>
