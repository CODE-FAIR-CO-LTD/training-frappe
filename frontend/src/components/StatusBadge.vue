<script setup lang="ts">
/**
 * Coloured badge for a status value.
 * Props: `status` (required). One component = one colour scheme for the whole app.
 */
import { Badge } from 'frappe-ui'
import { computed } from 'vue'

const props = defineProps<{ status: string }>()

type Theme = 'gray' | 'blue' | 'green' | 'amber' | 'red' | 'violet'
const THEMES: Record<string, Theme> = {
	Draft: 'gray',
	Open: 'blue',
	'In Progress': 'amber',
	'Under Maintenance': 'amber',
	Approved: 'green',
	Completed: 'green',
	Active: 'green',
	Rejected: 'red',
	Cancelled: 'red',
	Retired: 'red',
	Inactive: 'gray',
	Urgent: 'red',
	High: 'amber',
	Medium: 'blue',
	Low: 'gray',
}

const theme = computed<Theme>(() => THEMES[props.status] ?? 'gray')
</script>

<template>
	<Badge :label="status" :theme="theme" variant="subtle" />
</template>
