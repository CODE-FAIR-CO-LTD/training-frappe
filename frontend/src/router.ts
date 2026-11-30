import { createRouter, createWebHistory } from 'vue-router'

// Every page is loaded lazily (import() = separate JS file), so the first page loads faster.
const routes = [
	{ path: '/', name: 'Dashboard', component: () => import('@/pages/Dashboard.vue') },
	{ path: '/machines', name: 'Machines', component: () => import('@/pages/MachineList.vue') },
	{ path: '/machines/:name', name: 'Machine', component: () => import('@/pages/MachineDetail.vue'), props: true },
	{ path: '/spare-parts', name: 'SpareParts', component: () => import('@/pages/SparePartList.vue') },
	{ path: '/requests', name: 'Requests', component: () => import('@/pages/RequestList.vue') },
	{ path: '/requests/new', name: 'NewRequest', component: () => import('@/pages/RequestNew.vue') },
	// After /requests/new, otherwise "new" would be treated as a request name.
	{
		path: '/requests/:name',
		name: 'Request',
		component: () => import('@/pages/RequestDetail.vue'),
		props: true,
	},
	{ path: '/work-orders', name: 'WorkOrders', component: () => import('@/pages/WorkOrderList.vue') },
	{
		path: '/work-orders/:name',
		name: 'WorkOrder',
		component: () => import('@/pages/WorkOrderDetail.vue'),
		props: true,
	},
	{ path: '/my-work-orders', name: 'MyWorkOrders', component: () => import('@/pages/MyWorkOrders.vue') },
	{ path: '/reports', name: 'Reports', component: () => import('@/pages/Reports.vue') },
	{ path: '/:pathMatch(.*)*', redirect: '/' },
]

// All URLs live under /maintenance (see website_route_rules in hooks.py).
export const router = createRouter({
	history: createWebHistory('/maintenance'),
	routes,
})
