/**
 * Who is logged in, and with which maintenance roles?
 *
 * A *composable* is a function that uses Vue's Composition API (ref, computed, watch,
 * or other composables) and returns reactive state. Every page can call useSession();
 * the request is made only once because the state is created once, at module level.
 *
 * Roles are used to show or hide menu items and buttons. That is a convenience only:
 * the server checks permissions again for every request.
 */
import { FrappeResponseError, useCall } from 'frappe-ui'
import { computed } from 'vue'

export interface SessionInfo {
	user: string
	full_name: string
	roles: string[]
	is_manager: boolean
	is_technician: boolean
}

let sessionCall: ReturnType<typeof useCall<SessionInfo>> | null = null

export function useSession() {
	if (!sessionCall) {
		// useCall = reactive wrapper around one request. GET + immediate: it runs right away.
		// /api/v2/... because frappe-ui's data composables expect the v2 response shape {data}.
		sessionCall = useCall<SessionInfo>({
			url: '/api/v2/method/factory_training.api.session.get_session_info',
			onError(error) {
				// Not logged in: Guest may not call this method (PermissionError, HTTP 403).
				// Go to Frappe's login page and come back afterwards.
				if (error instanceof FrappeResponseError && error.type === 'PermissionError') {
					window.location.href = `/login?redirect-to=${encodeURIComponent(window.location.pathname)}`
				}
			},
		})
	}
	const session = sessionCall

	return {
		session,
		user: computed(() => session.data?.user ?? ''),
		fullName: computed(() => session.data?.full_name ?? ''),
		isManager: computed(() => Boolean(session.data?.is_manager)),
		isTechnician: computed(() => Boolean(session.data?.is_technician)),
		hasRole: (role: string) => Boolean(session.data?.roles.includes(role)),
	}
}
