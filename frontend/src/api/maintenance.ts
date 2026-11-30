/**
 * Business actions of the Factory Training backend (factory_training/api/*.py).
 *
 * Why a small wrapper module?
 *   - the dotted method paths live in ONE place,
 *   - every action gets typed parameters and a typed response,
 *   - pages read like the business ("approveRequest(name)") instead of HTTP details.
 *
 * `call()` from frappe-ui POSTs JSON to /api/method/<path> and resolves with the
 * method's return value. It rejects when the server raises (PermissionError,
 * ValidationError, ...): callers show the error with `errorMessage()`.
 *
 * Plain CRUD (lists, a single document) does NOT go through here: pages use
 * useList / useDoc / useNewDoc, which talk to Frappe's REST API directly.
 */
import { call } from 'frappe-ui'
import type { Priority, RequestStatus, WorkOrderStatus } from '@/types'

const REQUEST_API = 'factory_training.api.maintenance_request'
const WORK_ORDER_API = 'factory_training.api.maintenance_work_order'

export interface RequestResponse {
	name: string
	status: RequestStatus
	docstatus: number
	machine: string
	priority: Priority
	requested_by: string
	reviewed_by: string | null
	changed: boolean
}

export interface WorkOrderResponse {
	name: string
	status: WorkOrderStatus
	docstatus: number
	machine: string
	maintenance_request: string | null
	assigned_technician: string | null
	total_labor_cost: number
	total_parts_cost: number
	total_cost: number
	changed: boolean
}

export interface PartInput {
	spare_part: string
	quantity: number
}

export function createRequest(args: {
	machine: string
	problem_description: string
	priority: Priority
	send_for_review?: boolean
}) {
	return call<RequestResponse>(`${REQUEST_API}.create_request`, args)
}

export function approveRequest(request: string, review_comment?: string) {
	return call<RequestResponse>(`${REQUEST_API}.approve_request`, { request, review_comment })
}

export function rejectRequest(request: string, review_comment: string) {
	return call<RequestResponse>(`${REQUEST_API}.reject_request`, { request, review_comment })
}

export function createWorkOrder(args: { maintenance_request: string; assigned_technician?: string }) {
	return call<WorkOrderResponse>(`${WORK_ORDER_API}.create_work_order`, args)
}

export function assignTechnician(work_order: string, technician: string) {
	return call<WorkOrderResponse>(`${WORK_ORDER_API}.assign_technician`, { work_order, technician })
}

export function startMaintenance(work_order: string) {
	return call<WorkOrderResponse>(`${WORK_ORDER_API}.start_maintenance`, { work_order })
}

export function completeMaintenance(args: {
	work_order: string
	findings: string
	solution: string
	labor_hours: number
	parts: PartInput[]
}) {
	return call<WorkOrderResponse>(`${WORK_ORDER_API}.complete_maintenance`, args)
}
