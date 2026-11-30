/**
 * TypeScript shapes of the documents this frontend reads.
 *
 * They mirror the DocType JSON files in factory_training/maintenance_management/doctype/.
 * Only the fields the UI uses are listed. If you add a field to a DocType and want to show
 * it here, add it to the interface too — TypeScript will then tell you every place to update.
 */

export type MachineStatus = 'Active' | 'Under Maintenance' | 'Inactive' | 'Retired'
export type RequestStatus = 'Draft' | 'Open' | 'Approved' | 'Rejected' | 'Cancelled'
export type WorkOrderStatus = 'Draft' | 'Open' | 'In Progress' | 'Completed' | 'Cancelled'
export type Priority = 'Low' | 'Medium' | 'High' | 'Urgent'

export interface Machine {
	name: string
	machine_name: string
	machine_category?: string
	location?: string
	manufacturer?: string
	model?: string
	serial_number?: string
	installation_date?: string
	status: MachineStatus
	last_maintenance_date?: string
	next_maintenance_date?: string
	description?: string
}

export interface SparePart {
	name: string
	part_name: string
	unit_of_measure: string
	standard_cost: number
	is_active: 0 | 1
	description?: string
}

export interface MaintenanceRequest {
	name: string
	machine: string
	machine_name?: string
	priority: Priority
	status: RequestStatus
	request_date: string
	requested_by: string
	problem_description: string
	review_comment?: string
	reviewed_by?: string
	creation?: string
}

export interface WorkOrderPart {
	name?: string
	spare_part: string
	part_name?: string
	quantity: number
	unit_of_measure?: string
	unit_cost?: number
	amount?: number
}

export interface WorkOrder {
	name: string
	docstatus: 0 | 1 | 2
	maintenance_request?: string
	machine: string
	machine_name?: string
	maintenance_type: string
	status: WorkOrderStatus
	assigned_technician?: string
	technician_name?: string
	planned_start_date?: string
	planned_end_date?: string
	actual_start_date?: string
	actual_end_date?: string
	work_description?: string
	findings?: string
	solution?: string
	labor_hours?: number
	labor_rate?: number
	total_labor_cost?: number
	total_parts_cost?: number
	total_cost?: number
	parts?: WorkOrderPart[]
}

/** Response of factory_training.api.dashboard.get_summary */
export interface DashboardSummary {
	generated_on: string
	requests_by_status?: Partial<Record<RequestStatus, number>>
	work_orders_by_status?: Partial<Record<WorkOrderStatus, number>>
	total_cost_this_month?: number
	top_machines_by_cost_this_month?: Array<{
		machine: string
		machine_name: string
		work_orders: number
		total_cost: number
	}>
	machines_due?: Array<Pick<Machine, 'name' | 'machine_name' | 'location' | 'status' | 'next_maintenance_date'>>
}
