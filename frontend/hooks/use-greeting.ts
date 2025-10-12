import { useEffect, useMemo, useState } from "react";

import { apiClient } from "@/lib/fetching";


export function useGreeting() {
    const [username, setUsername] = useState<string>("");
    const [isLoading, setIsLoading] = useState<boolean>(true);
    const greeting = useMemo(() => {
        return username === ""
            ? "What are you doing here?"
            : `Welcome back, ${username}!`;
    }, [username]);
    useEffect(() => {
        const fetchUserName = async () => {
            try {
                setIsLoading(true);
                const user = await apiClient.fetchJson<{
                    id: string;
                    name: string;
                } | null>("/auth/me");
                if (user) setUsername(user.name);
            } catch { } finally {
                setIsLoading(false);
            }
        };
        void fetchUserName();
    }, []);
    return { greeting, isLoading }
}