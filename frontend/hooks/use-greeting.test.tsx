import { renderHook, waitFor } from "@testing-library/react"
import { beforeEach, describe, expect, it, vi } from "vitest"

describe("useGreeting", () => {
  beforeEach(() => {
    vi.resetModules()
    process.env.NEXT_PUBLIC_BACKEND_URL = "http://localhost:8000"
  })

  it("returns personalized greeting when the API responds with a user", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ id: "user-1", name: "Kent" }),
      }),
    )

    const { useGreeting } = await import("./use-greeting")
    const { result } = renderHook(() => useGreeting())

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false)
    })

    expect(result.current.greeting).toBe("Welcome back, Kent!")
  })
})
