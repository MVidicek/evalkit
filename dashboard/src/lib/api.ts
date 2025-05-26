/** API client for the EvalKit backend. */

import type {
	EvalSummary,
	EvalDetail,
	PaginatedResponse,
	PromptSummary,
	PromptVersion,
	DatasetSummary,
	DashboardStats
} from './types';

const BASE_URL = import.meta.env.VITE_API_URL
	? `${import.meta.env.VITE_API_URL}/api`
	: '/api';

async function fetchJSON<T>(path: string, init?: RequestInit): Promise<T> {
	const res = await fetch(`${BASE_URL}${path}`, {
		headers: { 'Content-Type': 'application/json', ...init?.headers },
		...init
	});
	if (!res.ok) {
		const body = await res.text();
		throw new Error(`API error ${res.status}: ${body}`);
	}
	return res.json();
}

// --- Evals ---

export async function listEvals(
	page = 1,
	perPage = 20,
	promptName?: string
): Promise<PaginatedResponse<EvalSummary>> {
	const params = new URLSearchParams({ page: String(page), per_page: String(perPage) });
	if (promptName) params.set('prompt_name', promptName);
	return fetchJSON(`/evals?${params}`);
}

export async function getEval(id: string): Promise<EvalDetail> {
	return fetchJSON(`/evals/${id}`);
}

export async function submitEval(data: Record<string, unknown>): Promise<{ id: string }> {
	return fetchJSON('/evals', { method: 'POST', body: JSON.stringify(data) });
}

// --- Prompts ---

export async function listPrompts(): Promise<PromptSummary[]> {
	return fetchJSON('/prompts');
}

export async function getPromptVersions(name: string): Promise<PromptVersion[]> {
	return fetchJSON(`/prompts/${encodeURIComponent(name)}`);
}

export async function createPrompt(data: {
	name: string;
	template: string;
	version: string;
}): Promise<{ status: string; id: string }> {
	return fetchJSON('/prompts', { method: 'POST', body: JSON.stringify(data) });
}

// --- Datasets ---

export async function listDatasets(): Promise<DatasetSummary[]> {
	return fetchJSON('/datasets');
}

export async function uploadDataset(file: File, name?: string): Promise<{ id: string }> {
	const formData = new FormData();
	formData.append('file', file);
	if (name) formData.append('name', name);

	const res = await fetch(`${BASE_URL}/datasets`, { method: 'POST', body: formData });
	if (!res.ok) throw new Error(`Upload failed: ${res.status}`);
	return res.json();
}

// --- Stats ---

export async function getStats(): Promise<DashboardStats> {
	return fetchJSON('/stats');
}

export async function healthCheck(): Promise<{ status: string }> {
	return fetchJSON('/health');
}
