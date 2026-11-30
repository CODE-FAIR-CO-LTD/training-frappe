<script setup lang="ts">
/** One number on the dashboard. */
defineProps<{ label: string; value: string | number; hint?: string; icon?: string }>()
</script>

<template>
	<div class="rounded-lg border border-outline-gray-2 bg-surface-base p-4">
		<div class="flex items-center gap-2 text-sm text-ink-gray-6">
			<span v-if="icon" :class="[icon, 'size-4']" />
			{{ label }}
		</div>
		<div class="mt-2 text-2xl font-semibold text-ink-gray-9">{{ value }}</div>
		<div v-if="hint" class="mt-1 text-sm text-ink-gray-5">{{ hint }}</div>
	</div>
</template>
