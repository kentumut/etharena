import asyncio
import json

from google import genai

from .embedding import embed_strings
from .schemas import AnswerResponse, QuestionResponse
from .db import get_questions, put_questions, get_questions_by_id

client = genai.Client()

MODEL = "gemini-2.5-flash"


EXTRACT_QUESTIONS_PROMPT = ""
HINT_PROMPT = """You are a tutor. Generate a hint for this question that helps without revealing the answer.

Question: {question}
Correct Answer: {correct_answer}
Previous Hints: {previous_hints}

Guidelines:
- Guide toward the solution without stating it directly
- Point to relevant concepts, formulas, or approaches
- If previous hints exist, be more specific than before
- Keep it brief (1-3 sentences)

Return JSON:
```json
{{
    "hint": "Your hint text here"
}}
```"""
CHECK_PROMPT = ""
FEEDBACK_PROMPT = """You are an assistant tasked with comparing and assessing two answers for open-ended questions. Your task is to compare a user answer with a provided answer (both containing lists of statements) and determine the level of correctness. Use the following criteria for your assessment:

Completely Correct: All statements in the user answer are consistent with the provided answer, with no contradictions. Statements rephrased differently but conveying the same meaning are considered consistent.

More Correct than Incorrect: The majority of statements in the user answer are consistent with the provided answer, with only minor contradictions present.

Equally Correct and Incorrect: The user answer contains a balanced mix (approximately equal) of consistent and inconsistent statements compared to the provided answer.

More Incorrect than Correct: The majority of statements in the user answer are inconsistent with the provided answer, with only minor consistent statements present.

Completely Incorrect: All statements in the user answer are inconsistent with the provided answer, with no consistent statements.

Compare the following two answers and assess their consistency:

Question: {question}

User Answer: {user_answer}

Provided Answer: {provided_answer}

Analyze the statements in both answers and determine which comparison result best fits based on the criteria provided.

Return JSON format as follows:
```json
{{
    "comparison_result": "Completely Correct/More Correct than Incorrect/Equally Correct and Incorrect/More Incorrect than Correct/Completely Incorrect",
    "justification": "Brief explanation of why this comparison result was chosen, highlighting key consistent and inconsistent statements.",
    "consistent_statements": "List or description of consistent statements",
    "inconsistent_statements": "List or description of inconsistent statements"
}}
```"""
ANSWER_PROMPT = ""
# We probably need a separate file for prompts


async def embed_and_put_database(questions: list[QuestionResponse]):
    embeddings = embed_strings([q.question for q in questions])
    put_questions(questions=questions, embeddings=embeddings)


async def search_questions_by_text(
    query: str, top_k: int = 5
) -> list[QuestionResponse]:
    """
    Searches for similar questions in the database based on the provided text query.

    Args:
        query (str): The text query to search for similar questions.
        top_k (int): The number of top similar questions to retrieve.

    Returns:
        list[QuestionResponse]: A list of similar questions from the database.
    """
    embedding = embed_strings([query])[0]
    return await asyncio.to_thread(get_questions, query=embedding, limit=top_k)


async def extract_question_from_file(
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
    question = QuestionResponse.model_validate(
        {**response.model_dump(), "aiGen": False}
    )
    asyncio.create_task(embed_and_put_database([question]))
    return [question]


async def get_or_generate_similar_questions(
    questions: list[QuestionResponse],
) -> list[QuestionResponse]:
    """
    Retrieves similar questions from the database. If none are good enough, generate new ones using AI from not so good ones.
    """
    embeddings = embed_strings([q.question for q in questions])
    question_lists = await asyncio.gather(
        *[asyncio.to_thread(get_questions, query=embedding) for embedding in embeddings]
    )
    return list({q.id: q for qs in question_lists for q in qs}.values())


async def generate_hint(questionId: str, previousHints: list[str] = []) -> str:
    """
    Generates hints for the given question and answer.

    We can add previous hints
    """
    question = get_questions_by_id([questionId])[0]

    # Get the correct answer
    correct_answer = "Not provided"
    if question.answer is not None:
        correct_answer = question.answer.answer

    # Format previous hints
    hints_text = (
        "None"
        if not previousHints
        else "\n".join([f"- {hint}" for hint in previousHints])
    )

    # Generate the prompt
    prompt = HINT_PROMPT.format(
        question=question.question,
        correct_answer=correct_answer,
        previous_hints=hints_text,
    )

    # Call the AI model
    response = await asyncio.to_thread(
        client.models.generate_content,
        model=MODEL,
        contents=[genai.types.Part.from_text(text=prompt)],
        config={"response_mime_type": "application/json"},
    )

    if not hasattr(response, "text") or response.text is None:
        raise RuntimeError("AI response is empty")

    try:
        hint_data = json.loads(response.text)
        if "hint" not in hint_data:
            raise ValueError("Response missing 'hint' field")
        return hint_data["hint"]
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse AI response as JSON: {e}")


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


from typing import Any, Dict


async def generate_feedback(
    question: QuestionResponse, userAnswer: AnswerResponse
) -> Dict[str, Any]:
    """
    Generates feedback for the given question and answer.
    Returns a dictionary with the feedback data.
    """
    prompt = FEEDBACK_PROMPT.format(
        question=question.question,
        user_answer=(
            userAnswer.answer if hasattr(userAnswer, "answer") else str(userAnswer)
        ),
        provided_answer=(
            question.answer if hasattr(question, "answer") else str(question)
        ),
    )
    response = await asyncio.to_thread(
        client.models.generate_content,
        model=MODEL,
        contents=genai.types.Part.from_text(text=prompt),
        config={"response_mime_type": "application/json"},
    )
    if not hasattr(response, "text") or response.text is None:
        raise RuntimeError("AI response is empty")
    try:
        feedback_data: Dict[str, Any] = json.loads(response.text)
        required_fields = [
            "comparison_result",
            "justification",
            "consistent_statements",
            "inconsistent_statements",
        ]
        if not all(field in feedback_data for field in required_fields):
            raise ValueError("Response missing required fields")
        return feedback_data  # Return the parsed dictionary
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Failed to parse AI response as JSON: {e}")


async def get_or_generate_answer(question: QuestionResponse) -> AnswerResponse:
    """
    Gets an answer from the field for the given question if provided in question itself; else generates.
    """
    if question.answer is not None:
        return question.answer
    raise NotImplementedError
