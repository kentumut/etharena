import { apiClient } from "@/lib/fetching";

const IS_TEST = process.env.NEXT_PUBLIC_ENV === "test";

export interface QuestionAnswer {
  id: string;
  value: string;
}

export enum AnswerType {
  NUMERIC = "numeric",
  TRUEFALSE = "truefalse",
  OPENENDED = "openended",
  MULTIPLECHOICE = "multiplechoice",
}

export interface Question {
  id: string;
  question: string;
  aiGen: boolean;
  answerOptions?: string[];
  answerType: AnswerType;
  answer: QuestionAnswer;
  authorID: string;
}

export interface FeedbackResponse {
  comparison_result: string;
  justification: string;
  consistent_statements: string;
  inconsistent_statements: string;
}

const mockQuestions = [
  {
    id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c111",
    question:
      "Compute the class averages below:\n\nClass1: $\\frac{1}{1+12+7}=\\frac{5}{100}$  \r\nClass2: $\\frac{42}{10+8+42}=\\frac{42}{60}$  \r\nClass3: $\\frac{3}{16+1+3}=\\frac{15}{100}$  \r\nAverage: $\\frac{90}{100}/3 = \\underline{\\underline{0.3}}$",
    aiGen: true,
    answerType: AnswerType.NUMERIC,
    answer: {
      id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c112",
      value: "0.3", // Changed from "answer" to "value"
    },
    authorID: "user_001",
  },
  {
    id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c113",
    question:
      "The expression $\\frac{2}{4}$ is equal to $0.5$. **True or False?**",
    aiGen: false,
    answerType: AnswerType.TRUEFALSE,
    answer: {
      id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c114",
      value: "True", // Changed from "answer" to "value"
    },
    authorID: "teacher_042",
  },
  {
    id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c115",
    question:
      "Explain why the average value of the dataset $[1, 2, 3, 4, 5]$ is equal to the middle value.",
    aiGen: true,
    answerType: AnswerType.OPENENDED,
    answer: {
      id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c116",
      // Changed from "answer" to "value"
      value:
        "Because the data are evenly spaced and symmetric, the mean equals the median, which is the middle value (3).",
    },
    authorID: "ai_model_01",
  },
  {
    id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c115",
    question:
      "Which of the following is the middle value of the dataset $[1, 2, 3, 4, 5]$?",
    aiGen: true,
    answerType: AnswerType.MULTIPLECHOICE,
    answer: {
      id: "018f8e82-9d6c-7c3a-b4a4-187d5d25c116",
      value: "3", // Changed from "answer" to "value"
    },
    choices: ["1", "2", "3", "4", "5"],
    authorID: "ai_model_01",
  },
];

export interface GenerateQuestionRequest {
  source: Blob | File;
  filename?: string;
}

export async function generateQuestion({
  source,
  filename,
}: GenerateQuestionRequest): Promise<Question> {
  if (!source) {
    throw new Error("A selection image is required to generate a question");
  }

  if (IS_TEST) {
    // Fix: Ensure answerType is a string to match the Question interface
    const mock = {
      ...mockQuestions[3],
      answerType: String(mockQuestions[3].answerType),
    };
    return mock as Question;
  }

  const fileToSend =
    source instanceof File
      ? source
      : new File([source], filename ?? "selection.png", {
          type: source.type || "image/png",
        });

  console.log("File to send :", fileToSend.size);
  console.log("File to send type :", fileToSend.type);

  const formData = new FormData();
  formData.append("file", fileToSend, fileToSend.name);

  const questions = await apiClient.fetchWithJsonResponse<Question[]>(
    "/question/generate",
    {
      body: formData,
      method: "POST",
    },
  );

  // Fix: Ensure answerType is a string to match the Question interface
  if (questions && questions.length > 0) {
    const question = questions[0];
    return question;
  }

  throw new Error("No question generated from API");
}

function normalizeAnswer(value: string | undefined | null): string {
  return (value ?? "").replace(/\s+/g, " ").trim().toLowerCase();
}

const mockHints: Record<string, string> = IS_TEST
  ? {
      [mockQuestions[0].id]: "Average the three class fractions as decimals.",
      [mockQuestions[1].id]: "Simplify 2/4 first before deciding True/False.",
      [mockQuestions[2].id]: "Consider symmetry and evenly spaced numbers.",
    }
  : {};

export async function getHint(params: {
  questionId: string;
  hints?: string[];
}): Promise<string> {
  const { questionId, hints } = params;
  // Return a canned hint from the mock map or a generic fallback
  return apiClient.fetchJson<string>(
    `/question/hints?questionId=${questionId}`,
    {
      method: "POST",
      body: JSON.stringify(hints || []),
    },
  );
}

export async function checkAnswer(params: {
  questionId: string;
  userAnswer: string;
  expectedAnswer?: string;
  answerType?: string;
}): Promise<boolean> {
  const { questionId, userAnswer, expectedAnswer, answerType } = params;

  // For non-open-ended questions, validate on the frontend
  if (
    userAnswer &&
    (answerType === "multiplechoice" ||
      answerType === "truefalse" ||
      answerType === "numeric")
  ) {
    // Submit answer to backend without checking (for fast evaluation)
    await apiClient.fetchJson("/question/submit", {
      method: "POST",
      body: JSON.stringify({ questionId, userAnswer: { value: userAnswer } }),
      headers: { "Content-Type": "application/json" },
    });

    // If expectedAnswer is an object with a value property, extract it
    let expected = expectedAnswer;
    if (
      expectedAnswer &&
      typeof expectedAnswer === "object" &&
      "value" in expectedAnswer
    ) {
      // @ts-ignore
      expected = expectedAnswer.value;
    }
    console.log(userAnswer, expected);
    switch (answerType) {
      case "numeric":
        return normalizeAnswer(userAnswer) === normalizeAnswer(expected);

      case "truefalse":
        // Just compare normalized answers, no answerOptions
        return normalizeAnswer(userAnswer) === normalizeAnswer(expected);

      case "multiplechoice":
        // Just compare normalized answers, no answerOptions
        return normalizeAnswer(userAnswer) === normalizeAnswer(expected);

      default:
        break;
    }
  }

  // For open-ended questions or when answer info is missing, use backend validation
  return apiClient.fetchJson<boolean>("/question/check", {
    method: "POST",
    body: JSON.stringify({ questionId, userAnswer: { value: userAnswer } }),
    headers: { "Content-Type": "application/json" },
  });
}

export async function getFeedback(params: {
  questionId: string;
  userAnswer: string;
}): Promise<FeedbackResponse> {
  const { questionId, userAnswer } = params;
  return apiClient.fetchJson<FeedbackResponse>("/question/feedback", {
    method: "POST",
    body: JSON.stringify({ questionId, userAnswer: { value: userAnswer } }),
    headers: { "Content-Type": "application/json" },
  });
}
