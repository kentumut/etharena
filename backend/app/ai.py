from .schemas import QuestionResponse, AnswerResponse


async def extract_questions_from_pdf(file: bytes) -> list[QuestionResponse]:
    """
    Extracts questions from the given PDF file using AI.

    This is a stub function. The actual implementation would involve using an AI model to parse the PDF and extract questions.
    """
    raise NotImplementedError


async def extract_questions_from_image(file: bytes) -> list[QuestionResponse]:
    """
    Extracts questions from the given image file using AI.

    This is a stub function. The actual implementation would involve using an AI model to parse the image and extract questions.
    """
    raise NotImplementedError


async def get_or_generate_similar_questions(
    questions: list[QuestionResponse],
) -> list[QuestionResponse]:
    """
    Retrieves similar questions from the database. If none are good enough, generate new ones using AI from not so good ones.
    """
    raise NotImplementedError


async def generate_hints(
    question: QuestionResponse, answer: AnswerResponse, previousHints: list[str] = []
) -> str:
    """
    Generates hints for the given question and answer.

    We can add previous hints
    """
    raise NotImplementedError


async def check_answer(question: QuestionResponse, answer: AnswerResponse) -> bool:
    """
    Checks if the given answer is correct for the provided question.

    TODO: Make multiple levels of correctness
    """
    raise NotImplementedError


async def generate_feedback(question: QuestionResponse, answer: AnswerResponse) -> str:
    """
    Generates feedback for the given question and answer.
    """
    raise NotImplementedError
