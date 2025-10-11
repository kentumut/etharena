import asyncio

from google import genai

from .schemas import AnswerResponse, QuestionResponse

client = genai.Client()

MODEL = "gemini-2.5-flash"


EXTRACT_QUESTIONS_PROMPT = ""
HINT_PROMPT = ""
CHECK_PROMPT = ""
FEEDBACK_PROMPT = ""
ANSWER_PROMPT = ""
# We probably need a separate file for prompts


async def extract_questions_from_file(
    file: bytes, mime_type: str
) -> list[QuestionResponse]:
    """
    Extracts questions from the given file using AI.

    This is a stub function. The actual implementation would involve using an AI model to parse the file and extract questions.

    """

    response = await asyncio.to_thread(
        client.models.generate_content,
        model=MODEL,
        contents=[
            genai.types.Part.from_text(text=EXTRACT_QUESTIONS_PROMPT),
            genai.types.Part.from_bytes(data=file, mime_type=mime_type),
        ],
    )
    return [
        QuestionResponse.model_validate({**item, "aiGen": False})
        for item in response.model_dump()
    ]


async def get_or_generate_similar_questions(
    questions: list[QuestionResponse],
) -> list[QuestionResponse]:
    """
    Retrieves similar questions from the database. If none are good enough, generate new ones using AI from not so good ones.
    """
    raise NotImplementedError


async def generate_hint(
    question: QuestionResponse, previousHints: list[str] = []
) -> str:
    """
    Generates hints for the given question and answer.

    We can add previous hints
    """
    raise NotImplementedError


async def check_answer(question: QuestionResponse, userAnswer: AnswerResponse) -> bool:
    """
    Checks if the given answer is correct for the provided question.

    TODO: Make multiple levels of correctness
    """
    response = await asyncio.to_thread(
        client.models.generate_content,
        model=MODEL,
        contents=[
            genai.types.Part.from_text(
                text=f"Check if the answer '{userAnswer}' is correct for the question '{question.question}'. Answer with 'true' or 'false'."
            )
        ],
    )
    if response.text is None:
        raise RuntimeError("AI response is empty")

    return response.text.lower() == "true"  # TODO: Rework


async def generate_feedback(
    question: QuestionResponse, userAnswer: AnswerResponse
) -> str:
    """
    Generates feedback for the given question and answer.
    """
    raise NotImplementedError


async def get_or_generate_answer(question: QuestionResponse) -> AnswerResponse:
    """
    Gets an answer from the field for the given question if provided in question itself; else generates.
    """
    if question.answer is not None:
        return question.answer
    raise NotImplementedError
