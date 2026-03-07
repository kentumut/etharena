import asyncio
import json
import os
from typing import Any

from google import genai

from .embedding import embed_strings
from .schemas import (
    QuestionResponse,
    AnswerCreate,
    FeedbackResponse,
    HintResponse,
    CheckAnswerResponse,
)
from .db.qdrant import get_questions, put_questions, get_questions_by_id
from .config import app_settings

MODEL = "gemini-2.5-flash"


def get_ai_client() -> Any:
    api_key = app_settings.gemini_api_key or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is required for AI-backed endpoints")
    return genai.Client(api_key=api_key).aio


EXTRACT_QUESTIONS_PROMPT = """You are an expert data extraction agent specializing in academic materials. Your task is to meticulously parse text from ETH exam sections, identify all questions, and convert them into a single, valid JSON object with a nested structure.

**Primary Directive:**
- Analyze the provided text for question hierarchies.
- Extract questions based on the rules and schema below, nesting sub-questions within their parents.
- Your output must be ONLY the JSON object, with no surrounding text or explanations.

---

### **Core Extraction Rules**

1.  **Hierarchical Structure:** Identify parent questions and their sub-questions (e.g., `T2` is the parent of `T2.a` and `T2.b`). Parent questions must contain their sub-questions within a `sub_questions` array. The introductory text/context of the parent should be stored in its `text` field.
2.  **Parent Question Fields:** For parent questions that only provide context and are not directly answerable, set their `type` and `answer` fields to `null`.
3.  **Visual Content Exclusion:** **Crucially, skip any question or sub-question that requires interpreting a diagram, image, or graph.**
4.  **Markdown for Text:** The question body in the `"text"` field **must** use Markdown for formatting (lists, code blocks, etc.).
5.  **Handling Missing Information:**
    - If a point value is not specified, set the `"points"` field to `null`.
    - If a question lacks a clear ID, generate a logical ID (e.g., `q_1`, `q_1.a`).

ALWAYS TRY TO PROVIDE AN ANSWER
---

### **Answer Field Schema**

This defines the structure of the `"answer"` field for **answerable** questions.

-   **`multiple_choice`**: `{ "choices": ["Option A", "Option B", ...] }`
-   **`true_false`**: `{ "choices": ["True", "False"] }`
-   **`ordering`**: `{ "items_to_order": ["Item 1", "Item 2", ...] }`
-   **`numerical` & `open_ended`**: `null`

---

### **JSON Schema**

Note the addition of the optional `sub_questions` array to allow for nesting.

```json
{
  "questions": [{
    "id": "string",
    "points": "integer | null",
    "type": "true_false|multiple_choice|numerical|open_ended|ordering|null",
    "text": "string (fully formatted markdown)",
    "answer": "object",
    "sub_questions": "[...array of question objects...]"
  }]
}
```
"""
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

GENERATE_SIMILAR_QUESTION_PROMPT = """You are an assistant that generates question-answer pairs for ETH university exam practice.

Given an original question and a set of similar questions from the database, generate ONE new question that is conceptually similar but avoids being too close to any existing question.

Original question:
{original_question}

Similar questions in database:
{similar_questions}

Generate a single new question with its corresponding answer that:
1. Is conceptually similar to the original question
2. Has variations in wording, context, or specific details
3. Avoids being too similar to the provided similar questions
4. Can be of any answer type (NUMERIC, TRUEFALSE, OPENENDED, or MULTIPLECHOICE)
5. For MULTIPLECHOICE questions, provide 3-5 answer options
6. For other question types, set answerOptions to null
7. Ensure the answer is accurate and appropriate

Return a JSON object with the following structure:
{{
  "question": "string",
  "answerType": "NUMERIC" | "TRUEFALSE" | "OPENENDED" | "MULTIPLECHOICE",
  "answerOptions": null or ["option1", "option2", ...],
  "answer": "string"
}}
"""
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
    results = await asyncio.to_thread(get_questions, query=embedding, limit=top_k)
    return [question for question, score in results]


async def extract_question_from_file(
    file: bytes, mime_type: str
) -> list[QuestionResponse]:
    """
    Extracts questions from the given file using AI.
    The function sends the file to the AI model, extracts the JSON response,
    and validates it using the QuestionResponse Pydantic model.
    """
    response = await get_ai_client().models.generate_content(
        model=MODEL,
        contents=[
            genai.types.Part.from_text(text=EXTRACT_QUESTIONS_PROMPT),
            genai.types.Part.from_bytes(data=file, mime_type=mime_type),
        ],
        config=genai.types.GenerateContentConfig(
            response_mime_type="application/json",
        ),
    )

    json_str = response.candidates[0].content.parts[0].text

    data = json.loads(json_str)

    # The AI returns a structure with a "questions" array
    # Extract the questions array and take only the first one
    questions_data = data.get("questions", [])

    if not questions_data:
        return []

    # Take only the first question
    first_question_data = questions_data[0]

    # Map AI response fields to QuestionResponse fields
    from uuid import uuid4
    from .schemas import AnswerResponse, AnswerType

    question_type = (
        first_question_data.get("type", "").lower()
        if first_question_data.get("type")
        else ""
    )
    answer_data = first_question_data.get("answer")

    # Map question type to AnswerType enum
    type_mapping = {
        "true_false": AnswerType.TRUEFALSE,
        "multiple_choice": AnswerType.MULTIPLECHOICE,
        "numerical": AnswerType.NUMERIC,
        "open_ended": AnswerType.OPENENDED,
        "ordering": AnswerType.MULTIPLECHOICE,  # Treat ordering as multiple choice
    }
    answer_type = type_mapping.get(question_type, AnswerType.OPENENDED)

    # Extract answer options based on type
    answer_options = None
    answer_value = None
    if answer_data:
        if "choices" in answer_data:
            answer_options = answer_data["choices"]
            # For now, use the first choice as the answer
            answer_value = answer_data["choices"][0] if answer_data["choices"] else None
        elif "items_to_order" in answer_data:
            answer_options = answer_data["items_to_order"]
            # Store the correct order as JSON string
            answer_value = json.dumps(answer_data["items_to_order"])

    # Create AnswerResponse if we have an answer
    answer_response = None
    if answer_value:
        answer_response = AnswerResponse(id=uuid4(), value=str(answer_value))

    # Create QuestionResponse
    question = QuestionResponse(
        id=uuid4(),
        question=first_question_data.get("text", ""),
        aiGen=False,
        answerType=answer_type,
        answerOptions=answer_options,
        answer=answer_response,
    )

    asyncio.create_task(embed_and_put_database([question]))

    return [question]


async def generate_similar_question(
    original_question: QuestionResponse,
    similar_questions: list[QuestionResponse],
) -> QuestionResponse:
    """
    Generates a single new question based on the original question and similar questions.
    """
    from uuid import uuid4
    from .schemas import AnswerResponse, AnswerType

    # Format similar questions for the prompt
    similar_questions_text = "\n".join(
        [
            f"- {q.question} (Type: {q.answerType}, Answer: {q.answer.value if q.answer else 'N/A'})"
            for q in similar_questions
        ]
    )
    if not similar_questions_text:
        similar_questions_text = "None"

    # Format original question
    original_question_json = json.dumps(
        {
            "question": original_question.question,
            "answerType": original_question.answerType.value,
            "answerOptions": original_question.answerOptions,
            "answer": original_question.answer.value
            if original_question.answer
            else None,
        }
    )

    prompt = GENERATE_SIMILAR_QUESTION_PROMPT.format(
        original_question=original_question_json,
        similar_questions=similar_questions_text,
    )

    response = await get_ai_client().models.generate_content(
        model=MODEL,
        contents=[genai.types.Part.from_text(text=prompt)],
        config=genai.types.GenerateContentConfig(
            response_mime_type="application/json",
        ),
    )

    if response.text is None:
        raise ValueError("AI response is empty")

    data = json.loads(response.text)

    # Map answer type string to enum
    type_mapping = {
        "NUMERIC": AnswerType.NUMERIC,
        "TRUEFALSE": AnswerType.TRUEFALSE,
        "OPENENDED": AnswerType.OPENENDED,
        "MULTIPLECHOICE": AnswerType.MULTIPLECHOICE,
    }
    answer_type = type_mapping.get(
        data.get("answerType", "OPENENDED"), AnswerType.OPENENDED
    )

    # Create answer response
    answer_response = None
    if data.get("answer"):
        answer_response = AnswerResponse(id=uuid4(), value=str(data["answer"]))

    # Create the new question
    new_question = QuestionResponse(
        id=uuid4(),
        question=data["question"],
        aiGen=True,
        answerType=answer_type,
        answerOptions=data.get("answerOptions"),
        answer=answer_response,
    )

    # Store the generated question in the database
    asyncio.create_task(embed_and_put_database([new_question]))

    return new_question


async def get_or_generate_similar_questions(
    questions: list[QuestionResponse],
    exclude_ids: set[str] = set(),
    similarity_threshold: float = 0.85,
    max_similarity: float = 0.95,
) -> list[QuestionResponse]:
    """
    Retrieves similar questions from the database, excluding those with IDs in exclude_ids.
    If no similar questions are within the similarity range, generates new ones.

    Args:
        questions: List of questions to find similar ones for
        exclude_ids: Set of question IDs to exclude from results
        similarity_threshold: Minimum similarity score (too low = not similar enough, triggers generation)
        max_similarity: Maximum similarity score (too high = too similar, triggers generation)
    """
    embeddings = embed_strings([q.question for q in questions])

    # Search with a low threshold to get all potential candidates
    question_lists_with_scores = await asyncio.gather(
        *[
            asyncio.to_thread(
                get_questions, query=embedding, threshold=0.5, ignore_ids=exclude_ids
            )
            for embedding in embeddings
        ]
    )

    result_questions = []

    for original_question, question_score_list in zip(
        questions, question_lists_with_scores
    ):
        # Filter by similarity range - must be similar enough but not TOO similar
        similar_questions = [
            q
            for q, score in question_score_list
            if similarity_threshold <= score <= max_similarity
        ]

        # If we have questions in the good similarity range, use them
        if similar_questions:
            result_questions.extend(similar_questions[:5])  # Limit to 5 per query
        else:
            # Generate a new question using any available questions as context
            context_questions = [q for q, score in question_score_list[:3]]

            new_question = await generate_similar_question(
                original_question,
                context_questions,
            )
            result_questions.append(new_question)

    # Deduplicate by id
    unique_questions = {}
    for q in result_questions:
        unique_questions[str(q.id)] = q

    return list(unique_questions.values())


async def generate_hint(questionId: str, previousHints: list[str] = []) -> str:
    """
    Generates hints for the given question and answer.

    We can add previous hints
    """
    question = get_questions_by_id([questionId])[0]

    # Get the correct answer
    correct_answer = "Not provided"
    if question.answer is not None:
        correct_answer = question.answer.value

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
    response = await get_ai_client().models.generate_content(
        model=MODEL,
        contents=[genai.types.Part.from_text(text=prompt)],
        config=genai.types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=HintResponse,
        ),
    )
    if response.text is None:
        raise ValueError("AI response is empty")

    hint_response = HintResponse.model_validate_json(response.text)
    return hint_response.hint


async def check_answer(questionId: str, userAnswer: AnswerCreate) -> bool:
    """
    Checks if the given answer is correct for the provided question.

    TODO: Make multiple levels of correctness
    """
    question = get_questions_by_id([questionId])[0]

    prompt = f"""Check if the user's answer is correct for the given question.

Question: {question.question}
User Answer: {userAnswer.value if hasattr(userAnswer, "value") else str(userAnswer)}
Correct Answer: {question.answer.value if question.answer else "Not provided"}

Determine if the user's answer is correct. Return your response in JSON format:
{{"is_correct": true}} or {{"is_correct": false}}
"""

    response = await get_ai_client().models.generate_content(
        model=MODEL,
        contents=[genai.types.Part.from_text(text=prompt)],
        config=genai.types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=CheckAnswerResponse,
        ),
    )
    if response.text is None:
        raise RuntimeError("AI response is empty")

    check_response = CheckAnswerResponse.model_validate_json(response.text)
    return check_response.is_correct


async def generate_feedback(
    questionId: str, userAnswer: AnswerCreate
) -> FeedbackResponse:
    """
    Generates feedback for the given question and answer.
    Returns a dictionary with the feedback data.
    """
    question = get_questions_by_id([questionId])[0]
    prompt = FEEDBACK_PROMPT.format(
        question=question.question,
        user_answer=(
            userAnswer.value if hasattr(userAnswer, "value") else str(userAnswer)
        ),
        provided_answer=(
            question.answer if hasattr(question, "answer") else str(question)
        ),
    )
    response = await get_ai_client().models.generate_content(
        model=MODEL,
        contents=genai.types.Part.from_text(text=prompt),
        config={
            "response_mime_type": "application/json",
            "response_schema": FeedbackResponse,
        },
    )
    if response.text is None:
        raise RuntimeError("AI response is empty")

    return FeedbackResponse.model_validate_json(response.text)
