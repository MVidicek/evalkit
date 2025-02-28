<script lang="ts">
	import { createEventDispatcher } from 'svelte';

	export let columns: { key: string; label: string; sortable?: boolean; align?: string }[] = [];
	export let rows: Record<string, unknown>[] = [];
	export let clickable = false;

	const dispatch = createEventDispatcher();

	let sortKey = '';
	let sortDir: 'asc' | 'desc' = 'desc';

	function handleSort(key: string) {
		if (sortKey === key) {
			sortDir = sortDir === 'asc' ? 'desc' : 'asc';
		} else {
			sortKey = key;
			sortDir = 'desc';
		}
	}

	$: sortedRows = (() => {
		if (!sortKey) return rows;
		return [...rows].sort((a, b) => {
			const aVal = a[sortKey];
			const bVal = b[sortKey];
			if (aVal == null && bVal == null) return 0;
			if (aVal == null) return 1;
			if (bVal == null) return -1;
			const cmp = aVal < bVal ? -1 : aVal > bVal ? 1 : 0;
			return sortDir === 'asc' ? cmp : -cmp;
		});
	})();

	function handleRowClick(row: Record<string, unknown>) {
		if (clickable) dispatch('rowclick', row);
	}
</script>

<div class="overflow-x-auto bg-white rounded-lg shadow">
	<table class="min-w-full divide-y divide-gray-200">
		<thead class="bg-gray-50">
			<tr>
				{#each columns as col}
					<th
						class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider
							{col.sortable ? 'cursor-pointer hover:text-gray-700 select-none' : ''}
							{col.align === 'right' ? 'text-right' : ''}"
						on:click={() => col.sortable && handleSort(col.key)}
					>
						<span class="flex items-center gap-1 {col.align === 'right' ? 'justify-end' : ''}">
							{col.label}
							{#if col.sortable && sortKey === col.key}
								<span class="text-blue-500">{sortDir === 'asc' ? '\u2191' : '\u2193'}</span>
							{/if}
						</span>
					</th>
				{/each}
			</tr>
		</thead>
		<tbody class="bg-white divide-y divide-gray-200">
			{#each sortedRows as row}
				<tr
					class="{clickable ? 'cursor-pointer hover:bg-gray-50' : ''}"
					on:click={() => handleRowClick(row)}
				>
					{#each columns as col}
						<td class="px-4 py-3 text-sm text-gray-900 {col.align === 'right' ? 'text-right' : ''}">
							<slot name="cell" {col} {row} value={row[col.key]}>
								{row[col.key] ?? '-'}
							</slot>
						</td>
					{/each}
				</tr>
			{/each}
			{#if rows.length === 0}
				<tr>
					<td colspan={columns.length} class="px-4 py-8 text-center text-sm text-gray-500">
						No data available
					</td>
				</tr>
			{/if}
		</tbody>
	</table>
</div>
