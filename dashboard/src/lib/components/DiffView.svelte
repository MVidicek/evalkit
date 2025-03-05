<script lang="ts">
	export let oldText = '';
	export let newText = '';
	export let oldLabel = 'Previous';
	export let newLabel = 'Current';

	interface DiffLine {
		type: 'same' | 'add' | 'remove';
		text: string;
	}

	function computeDiff(a: string, b: string): DiffLine[] {
		const aLines = a.split('\n');
		const bLines = b.split('\n');
		const result: DiffLine[] = [];

		// Simple line-by-line diff using LCS approach
		const m = aLines.length;
		const n = bLines.length;

		// Build LCS table
		const dp: number[][] = Array.from({ length: m + 1 }, () => Array(n + 1).fill(0));
		for (let i = 1; i <= m; i++) {
			for (let j = 1; j <= n; j++) {
				if (aLines[i - 1] === bLines[j - 1]) {
					dp[i][j] = dp[i - 1][j - 1] + 1;
				} else {
					dp[i][j] = Math.max(dp[i - 1][j], dp[i][j - 1]);
				}
			}
		}

		// Backtrack to produce diff
		let i = m, j = n;
		const stack: DiffLine[] = [];
		while (i > 0 || j > 0) {
			if (i > 0 && j > 0 && aLines[i - 1] === bLines[j - 1]) {
				stack.push({ type: 'same', text: aLines[i - 1] });
				i--; j--;
			} else if (j > 0 && (i === 0 || dp[i][j - 1] >= dp[i - 1][j])) {
				stack.push({ type: 'add', text: bLines[j - 1] });
				j--;
			} else {
				stack.push({ type: 'remove', text: aLines[i - 1] });
				i--;
			}
		}

		return stack.reverse();
	}

	$: diff = computeDiff(oldText, newText);
</script>

<div class="bg-white rounded-lg shadow overflow-hidden">
	<div class="flex border-b border-gray-200 text-xs font-medium text-gray-500">
		<div class="px-4 py-2 bg-red-50 flex-1">{oldLabel}</div>
		<div class="px-4 py-2 bg-green-50 flex-1">{newLabel}</div>
	</div>
	<div class="font-mono text-sm">
		{#each diff as line, idx}
			<div
				class="px-4 py-0.5 border-l-2
					{line.type === 'add' ? 'bg-green-50 border-green-400 text-green-800' :
					 line.type === 'remove' ? 'bg-red-50 border-red-400 text-red-800' :
					 'border-transparent text-gray-700'}"
			>
				<span class="select-none text-gray-400 mr-2 inline-block w-4 text-right">
					{line.type === 'add' ? '+' : line.type === 'remove' ? '-' : ' '}
				</span>
				{line.text || '\u00a0'}
			</div>
		{/each}
	</div>
</div>
