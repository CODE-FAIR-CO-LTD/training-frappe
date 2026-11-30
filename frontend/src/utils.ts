/** Turn any error thrown by call(), useCall(), useList() or useDoc() into readable text. */
export function errorMessage(error: unknown): string {
	if (!error) return ''
	const e = error as { messages?: string[]; message?: string }
	// call() (v1 API): Frappe's msgprint messages, already cleaned of HTML by frappe-ui.
	if (Array.isArray(e.messages) && e.messages.length) return e.messages.join('\n')
	// useCall/useList/useDoc (v2 API): FrappeResponseError, message = "ExceptionType: text".
	if (e.message) return e.message.replace(/^[A-Za-z]+Error: /, '')
	return String(error)
}

export function formatCurrency(value?: number | null): string {
	return new Intl.NumberFormat('th-TH', { style: 'currency', currency: 'THB' }).format(value || 0)
}

export function formatDate(value?: string | null): string {
	if (!value) return '—'
	return new Date(value.replace(' ', 'T')).toLocaleDateString('th-TH', {
		year: 'numeric',
		month: 'short',
		day: 'numeric',
	})
}
