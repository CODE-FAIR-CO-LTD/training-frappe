/**
 * Keep a frappe-ui list in sync with filter inputs.
 *
 * useList() refetches automatically when its `filters` change. But it implements
 * "load more" pagination: next() increases `start` and APPENDS the next page. If the user
 * loaded page 2 and then changes a filter, the list would fetch page 2 of the new result
 * and append it to the old rows. This helper moves the list back to the first page whenever
 * the filters change, so the rows are replaced instead.
 */
import { type WatchSource, watch } from 'vue'

interface PagedList {
	start: number
	previous: () => void
}

export function resetOnFilterChange(list: PagedList, filters: WatchSource) {
	watch(
		filters,
		() => {
			while (list.start > 0) list.previous()
		},
		{ deep: true },
	)
}
