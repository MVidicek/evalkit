/** Core TypeScript types for the EvalKit dashboard. */

export interface EvalSummary {
	id: string;
	prompt_name: string;
	prompt_version: string;
	models: string[];
	scorer_names: string[];
	avg_score: number;
	num_examples: number;
	duration_ms: number;
	total_cost: number;
	created_at: string;
}

export interface ExampleDetail {
	id: number;
	input: Record<string, unknown>;
	expected: string | null;
	outputs: Record<string, string>;
	scores: Record<string, Record<string, { score: number; reasoning: string | null }>>;
	latencies_ms: Record<string, number>;
}

export interface EvalDetail extends EvalSummary {
	min_score: number;
	max_score: number;
	pass_rate: number;
	examples: ExampleDetail[];
}

export interface PaginatedResponse<T> {
	items: T[];
	total: number;
	page: number;
	per_page: number;
}

export interface PromptSummary {
	name: string;
	latest_version: string;
	version_count: number;
	created_at: string;
}

export interface PromptVersion {
	id: string;
	name: string;
	template: string;
	version: string;
	content_hash: string;
	created_at: string;
}

export interface DatasetSummary {
	id: string;
	name: string;
	path: string;
	row_count: number;
	created_at: string;
}

export interface DashboardStats {
	total_runs: number;
	avg_score: number;
	total_cost: number;
	total_examples: number;
	most_tested_prompt: string | null;
}

export type ScoreLevel = 'high' | 'mid' | 'low';

export function scoreLevel(score: number): ScoreLevel {
	if (score >= 0.8) return 'high';
	if (score >= 0.5) return 'mid';
	return 'low';
}

export function scoreColor(score: number): string {
	const level = scoreLevel(score);
	switch (level) {
		case 'high': return '#a6e3a1';
		case 'mid': return '#f9e2af';
		case 'low': return '#f38ba8';
	}
}

export function formatDuration(ms: number): string {
	if (ms < 1000) return `${Math.round(ms)}ms`;
	return `${(ms / 1000).toFixed(1)}s`;
}

export function formatCost(cost: number): string {
	if (cost === 0) return '$0.00';
	if (cost < 0.01) return `$${cost.toFixed(4)}`;
	return `$${cost.toFixed(2)}`;
}

export function formatDate(iso: string): string {
	return new Date(iso).toLocaleDateString('en-US', {
		month: 'short',
		day: 'numeric',
		year: 'numeric',
		hour: '2-digit',
		minute: '2-digit',
	});
}
