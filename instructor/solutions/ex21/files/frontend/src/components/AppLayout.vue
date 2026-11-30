<script setup lang="ts">
/** Sidebar navigation + page area. Menu items depend on the user's roles. */
import { call } from 'frappe-ui'
import { computed } from 'vue'
import { useSession } from '@/composables/useSession'

const { fullName, user, isManager, isTechnician, hasRole } = useSession()

const navigation = computed(() => {
	const items = [
		{ label: 'แดชบอร์ด', to: '/', icon: 'lucide-layout-dashboard', show: true },
		{ label: 'เครื่องจักร', to: '/machines', icon: 'lucide-factory', show: true },
		{
			label: 'อะไหล่',
			to: '/spare-parts',
			icon: 'lucide-package',
			show: !hasRole('Maintenance User') || isManager.value,
		},
		{ label: 'งานของฉัน', to: '/my-work-orders', icon: 'lucide-hard-hat', show: isTechnician.value },
		{ label: 'คำขอซ่อมบำรุง', to: '/requests', icon: 'lucide-clipboard-list', show: true },
		{
			label: 'ใบสั่งงานซ่อม',
			to: '/work-orders',
			icon: 'lucide-wrench',
			show: !hasRole('Maintenance User') || isManager.value,
		},
		{
			label: 'รายงาน',
			to: '/reports',
			icon: 'lucide-chart-column',
			show: isManager.value || hasRole('Maintenance Auditor'),
		},
	]
	return items.filter((item) => item.show)
})

async function logout() {
	await call('logout')
	window.location.href = '/login'
}
</script>

<template>
	<div class="flex h-screen bg-surface-base text-ink-gray-8">
		<aside class="flex w-60 shrink-0 flex-col border-r border-outline-gray-2 bg-surface-sidebar">
			<div class="px-4 py-4">
				<div class="text-lg font-semibold text-ink-gray-9">Factory Maintenance</div>
				<div class="text-sm text-ink-gray-5">Training Lab</div>
			</div>
			<nav class="flex-1 space-y-0.5 px-2">
				<RouterLink
					v-for="item in navigation"
					:key="item.to"
					:to="item.to"
					class="flex items-center gap-2 rounded px-2 py-1.5 text-base text-ink-gray-7 hover:bg-surface-gray-2"
					active-class="bg-surface-gray-3 font-medium text-ink-gray-9"
					:exact-active-class="item.to === '/' ? 'bg-surface-gray-3 font-medium text-ink-gray-9' : ''"
				>
					<span :class="[item.icon, 'size-4']" />
					{{ item.label }}
				</RouterLink>
			</nav>
			<div class="border-t border-outline-gray-2 px-4 py-3 text-sm">
				<div class="truncate font-medium text-ink-gray-8">{{ fullName }}</div>
				<div class="truncate text-ink-gray-5">{{ user }}</div>
				<div class="mt-2 flex gap-3">
					<a href="/app" class="text-ink-gray-6 hover:text-ink-gray-9">Desk</a>
					<button class="text-ink-gray-6 hover:text-ink-gray-9" @click="logout">ออกจากระบบ</button>
				</div>
			</div>
		</aside>
		<main class="flex-1 overflow-y-auto">
			<div class="mx-auto max-w-6xl px-8 py-6">
				<slot />
			</div>
		</main>
	</div>
</template>
