<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import type { EvalSummary } from '$lib/types';

	export let evals: EvalSummary[] = [];
	export let height = 300;

	let canvas: HTMLCanvasElement;
	let chart: any = null;

	$: chartData = evals
		.slice()
		.reverse()
		.map(e => ({
			x: new Date(e.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
			y: e.avg_score
		}));

	onMount(async () => {
		const { Chart, registerables } = await import('chart.js');
		Chart.register(...registerables);

		chart = new Chart(canvas, {
			type: 'line',
			data: {
				labels: chartData.map(d => d.x),
				datasets: [{
					label: 'Average Score',
					data: chartData.map(d => d.y),
					borderColor: '#3b82f6',
					backgroundColor: 'rgba(59, 130, 246, 0.1)',
					fill: true,
					tension: 0.3,
					pointRadius: 4,
					pointHoverRadius: 6,
				}]
			},
			options: {
				responsive: true,
				maintainAspectRatio: false,
				scales: {
					y: {
						beginAtZero: true,
						max: 1,
						ticks: {
							callback: (value: number | string) => `${(Number(value) * 100).toFixed(0)}%`
						}
					}
				},
				plugins: {
					tooltip: {
						callbacks: {
							label: (ctx: any) => `Score: ${(ctx.parsed.y * 100).toFixed(1)}%`
						}
					}
				}
			}
		});
	});

	onDestroy(() => {
		chart?.destroy();
	});

	$: if (chart && chartData.length > 0) {
		chart.data.labels = chartData.map(d => d.x);
		chart.data.datasets[0].data = chartData.map(d => d.y);
		chart.update();
	}
</script>

<div style="height: {height}px">
	<canvas bind:this={canvas}></canvas>
</div>
