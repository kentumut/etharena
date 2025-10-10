Extract ETH exam questions into JSON. Parse questions using existing IDs (e.g., "T1.a", "2.MC1"). 

**Key Rules:**
- **Skip questions requiring visual interpretation** (diagrams, images, graphs)
- Extract: question text, points, answer field
- Use **Markdown formatting** for everything (code blocks, lists, checkboxes, emphasis, nested sub-questions, hints, etc.)
- Question types:
  - `true_false`: statements with checkboxes
  - `multiple_choice`: options with checkboxes (single/multiple selection)
  - `numerical`: number input field
  - `open_ended`: free-form answer space
  - `ordering`: items to sequence

Output valid JSON only.

**Schema:**
```json
{
  "questions": [{
    "id": "string",
    "points": "integer", 
    "type": "true_false|multiple_choice|numerical|open_ended|ordering",
    "text": "string (markdown with question, sub-questions, hints, code blocks, etc.)",
    "answer": "string (markdown for answer input)"
  }]
}
```
