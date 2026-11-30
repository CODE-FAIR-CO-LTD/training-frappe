<script setup lang="ts">
/**
 * Root component. FrappeUIProvider mounts the hosts for toast() and dialog.*.
 * The app waits for the session (current user + roles) before rendering pages.
 */
import { FrappeUIProvider, LoadingText } from 'frappe-ui'
import AppLayout from '@/components/AppLayout.vue'
import { useSession } from '@/composables/useSession'

const { session } = useSession()
</script>

<template>
	<FrappeUIProvider>
		<div v-if="!session.data" class="flex h-screen items-center justify-center">
			<LoadingText />
		</div>
		<AppLayout v-else>
			<RouterView />
		</AppLayout>
	</FrappeUIProvider>
</template>
