import { beforeEach, describe, expect, it, vi } from "vitest"

describe("questionsService", () => {
  beforeEach(() => {
    vi.resetModules()
    process.env.NEXT_PUBLIC_BACKEND_URL = "http://localhost:8000"
    process.env.NEXT_PUBLIC_ENV = "development"
  })

  it("generates a question via multipart upload", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ([
        {
          id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c115",
          question: "Which value is the middle one?",
          aiGen: true,
          answerType: "multiplechoice",
          answerOptions: ["1", "2", "3"],
          answer: {
            id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c116",
            value: "3",
          },
        },
      ]),
    })
    vi.stubGlobal("fetch", fetchMock)

    const { generateQuestion } = await import("./questionsService")
    const question = await generateQuestion({
      source: new File(["content"], "selection.png", { type: "image/png" }),
    })

    expect(question.question).toBe("Which value is the middle one?")
    expect(fetchMock).toHaveBeenCalledOnce()
  })

  it("checks numeric answers locally after submitting to backend", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ message: "submitted" }),
      })
    vi.stubGlobal("fetch", fetchMock)

    const { checkAnswer } = await import("./questionsService")
    const isCorrect = await checkAnswer({
      questionId: "q-1",
      userAnswer: " 42 ",
      expectedAnswer: "42",
      answerType: "numeric",
    })

    expect(isCorrect).toBe(true)
    expect(fetchMock).toHaveBeenCalledOnce()
  })
})
