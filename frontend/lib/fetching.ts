class APIClient {
    private baseUrl: string;

    constructor() {
        const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
        console.log(`API BASE: ${apiBase}`);
        // I know, real ugly 
        this.baseUrl = apiBase?.replace(/\/+$/, '') || 'https://24.hackathon.ethz.ch/api';
    }

    async fetchWithJsonResponse<T>(endpoint: string, options?: RequestInit): Promise<T> {
        const response = await fetch(`${this.baseUrl}${endpoint}`, options);

        if (!response.ok) {
            throw new Error('Network response was not ok');
        }

        return response.json();
    }

    async fetchJson<T>(endpoint: string, options?: RequestInit): Promise<T> {
        return await this.fetchWithJsonResponse<T>(endpoint, { ...options, headers: { 'Content-Type': 'application/json', ...options?.headers } });
    }
}

export const apiClient = new APIClient();
