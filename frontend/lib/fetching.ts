class APIClient {
    private getBaseUrl(): string {
        const apiBase = process.env.NEXT_PUBLIC_BACKEND_URL;
        if (!apiBase) {
            throw new Error("NEXT_PUBLIC_BACKEND_URL is not configured");
        }
        return apiBase.replace(/\/+$/, '');
    }

    async fetchWithJsonResponse<T>(endpoint: string, options?: RequestInit): Promise<T> {
        const response = await fetch(`${this.getBaseUrl()}${endpoint}`, options);

        if (!response.ok) {
            throw new Error(`Network response was not ok: ${response.status}`);
        }

        return response.json();
    }

    async fetchJson<T>(endpoint: string, options?: RequestInit): Promise<T> {
        return await this.fetchWithJsonResponse<T>(endpoint, { ...options, headers: { 'Content-Type': 'application/json', ...options?.headers } });
    }
}

export const apiClient = new APIClient();
