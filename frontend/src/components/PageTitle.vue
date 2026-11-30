<script setup lang="ts">
/** Page heading with an optional subtitle and an `actions` slot for buttons. */
defineProps<{ title: string; subtitle?: string }>()
</script>

<template>
	<div class="mb-6 flex flex-wrap items-start justify-between gap-3">
		<div>
			<h1 class="text-2xl font-semibold text-ink-gray-9">{{ title }}</h1>
			<p v-if="subtitle" class="mt-1 text-base text-ink-gray-6">{{ subtitle }}</p>
		</div>
		<div class="flex items-center gap-2">
			<slot name="actions" />
		</div>
	</div>
</template>
