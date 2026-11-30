<script setup lang="ts">
/** Shown when a list has no rows. The default slot can hold a call-to-action button. */
withDefaults(defineProps<{ title: string; message?: string; icon?: string }>(), {
	icon: 'lucide-inbox',
})
</script>

<template>
	<div class="flex flex-col items-center justify-center rounded-lg border border-dashed border-outline-gray-2 px-6 py-12 text-center">
		<span :class="[icon, 'size-8 text-ink-gray-4']" />
		<p class="mt-3 text-lg font-medium text-ink-gray-8">{{ title }}</p>
		<p v-if="message" class="mt-1 max-w-md text-base text-ink-gray-6">{{ message }}</p>
		<div class="mt-4"><slot /></div>
	</div>
</template>
