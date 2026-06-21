import json
from typing import List, Dict, Any, Optional
from core.openai_wrapper import chat_completion

UNIVERSAL_SCHEMA_DESCRIPTION = """
You MUST output ONLY a JSON array.

Each question must use this exact JSON structure:

{
  "type": "mcq | tfng | fill | short | long | flashcard | logic | ascii | code",
  "question": "string",
  "options": ["A", "B", "C", "D"] or [],
  "answer": "string",
  "explanation": "string",
  "difficulty": "easy | medium | hard",
  "subject": "string",
  "tags": ["topic1", "topic2"]
}
QUESTION TYPE RULES:

1. "mcq":
   - Must include exactly 4 options.
   - "answer" must match one of the options.

2. "tfng":
   - Options MUST be: ["True", "False", "Not Given"].
   - "answer" MUST be one of those strings.

3. "fill":
   - Produce a sentence with one missing word or phrase.
   - Surround the missing part with "____".

4. "short":
   - Answer must be 1–2 sentences maximum.

5. "long":
   - Answer must be a structured explanation (3–6 sentences).

6. "flashcard":
   - "question" = front of the card.
   - "answer" = back of the card.
   - "options" = empty list.

7. "logic":
   - Use reasoning-style questions (why, inference, cause/effect).

8. "ascii":
   - Convert key part of the source to a simple ASCII diagram.
   - Store diagram inside the "question".
   - "options" = empty.

9. "code":
   - Use programming tasks: "fix the bug", "predict output", etc.
   - Surround code with triple backticks.

Rules:
- Always output valid JSON.
- If question type does not need options, use an empty array.
- Use clear explanations.
- Follow user-selected difficulty.
- Follow detected domain and subdomain.
- Use ASCII diagrams when requested.
- For math, use LaTeX inside $ $.
"""

def generate_questions(
    user_id: int,
    source_text: str,
    analysis: Dict[str, Any],
    q_types: List[str],
    difficulty: str,
    count: int,
    style: str,
    exam_type: str,
    target_language: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Main generator function.
    """

    language_line = (
        f"Write all questions, options, answers, and explanations in this language: {target_language}.\n"
        if target_language
        else ""
    )

    system_prompt = (
        "You are the Universal Study Engine. "
        "You convert source text into perfect questions using the Universal Schema.\n"
        + language_line
        + "\n"
        f"{UNIVERSAL_SCHEMA_DESCRIPTION}"
        "\n\nUse these detected properties:\n"
        f"- Domain: {analysis.get('domain')}\n"
        f"- Subdomain: {analysis.get('subdomain')}\n"
        f"- Difficulty estimate: {analysis.get('difficulty_estimate')}\n"
        "\nFollow user preferences strictly."
    )

    user_prompt = f"""
Source text:
<<<
{source_text}
>>>

User settings:
- Number of questions: {count}
- Allowed question types: {q_types}
- You MUST randomly mix ONLY these types and NEVER output types outside this list.
- Difficulty: {difficulty}
- Style: {style}
- Exam type: {exam_type}

For 'mcq' questions:

- Difficulty meaning:
  - "easy"  → simple, surface-level questions that check basic facts and direct statements.
  - "medium" → mix of understanding and reasoning; some inference, but still accessible.
  - "hard" → deeper, multi-step reasoning, trickier distractors, and synthesis across the passage.

- If difficulty = "easy"  → EXACTLY 3 options (A, B, C).
- If difficulty = "medium" → EXACTLY 4 options (A, B, C, D).
- If difficulty = "hard" → EXACTLY 5 options (A, B, C, D, E).


Output ONLY a pure JSON array. No text before or after.
"""



    try:
        resp = chat_completion(
            user_id,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            model="gpt-4o-mini",
            temperature=0.2,
            response_format={"type": "json_object"},
        )
        content = resp.choices[0].message.content
        data = json.loads(content)
        return data

    except Exception as e:
        print("🔥 GENERATOR ERROR:", str(e))
        return [{"error": str(e)}]
