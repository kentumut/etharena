import { beforeEach, describe, expect, it, vi } from "vitest"

describe("apiClient", () => {
  beforeEach(() => {
    vi.resetModules()
    vi.unstubAllGlobals()
    delete process.env.NEXT_PUBLIC_BACKEND_URL
  })

  it("throws when NEXT_PUBLIC_BACKEND_URL is missing", async () => {
    const { apiClient } = await import("./fetching")

    await expect(apiClient.fetchJson("/auth/me")).rejects.toThrow(
      "NEXT_PUBLIC_BACKEND_URL is not configured",
    )
  })

  it("trims trailing slashes from the configured base url", async () => {
    process.env.NEXT_PUBLIC_BACKEND_URL = "http://localhost:8000///"
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ ok: true }),
    })
    vi.stubGlobal("fetch", fetchMock)

    const { apiClient } = await import("./fetching")
    await apiClient.fetchJson("/auth/me")

    expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/auth/me", {
      headers: { "Content-Type": "application/json" },
    })
  })
})
