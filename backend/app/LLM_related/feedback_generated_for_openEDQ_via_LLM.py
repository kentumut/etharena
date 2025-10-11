from openai import OpenAI
import pandas as pd
import json
from tqdm import tqdm
import time
# API key :)
# You should probably put it into .env
new_api_key = "REMOVED"


def create_openai_client(api_key):
    return OpenAI(api_key=api_key)


def query_model(client, model, system_prompt, user_instruction):
    completion = client.chat.completions.create(
        model=model,
        temperature=0.0,
        max_tokens=500,
        response_format={"type": "json_object"},
        messages=[
            {"role": "user", "content": system_prompt + "\n\n" + user_instruction},
        ],
    )
    return completion.choices[0].message.content


SYS_BASE = """You are an assistant tasked with comparing and assessing two answers for open-ended questions.

Your task is to compare a user answer with a provided answer (both containing lists of statements) and determine the level of correctness.

Use the following criteria for your assessment:

**Completely Correct:** All statements in the user answer are consistent with the provided answer, with no contradictions. Statements rephrased differently but conveying the same meaning are considered consistent.

**More Correct than Incorrect:** The majority of statements in the user answer are consistent with the provided answer, with only minor contradictions present.

**Equally Correct and Incorrect:** The user answer contains a balanced mix (approximately equal) of consistent and inconsistent statements compared to the provided answer.

**More Incorrect than Correct:** The majority of statements in the user answer are inconsistent with the provided answer, with only minor consistent statements present.

**Completely Incorrect:** All statements in the user answer are inconsistent with the provided answer, with no consistent statements.
"""


USER_INSTRUCTION = """
Compare the following two answers and assess their consistency:

**User Answer:**
{user_answer}

**Provided Answer:**
{provided_answer}

Analyze the statements in both answers and determine which comparison result best fits based on the criteria provided.
"""


USER_FORMAT = """
Return JSON format as follows:
```json
{{
    "comparison_result": "Completely Correct/More Correct than Incorrect/Equally Correct and Incorrect/More Incorrect than Correct/Completely Incorrect",
    "justification": "Brief explanation of why this comparison result was chosen, highlighting key consistent and inconsistent statements.",
    "consistent_statements": "List or description of consistent statements",
    "inconsistent_statements": "List or description of inconsistent statements"
}}
```
"""

def main():

  # Configuration
  ## it's supposed to test over different GPT model, so far, we used the cheapest GPT model, i.e., 4o-mini
  models = ["gpt-4o-mini"]
  user_answer_file = "user_answer.json"
  provided_answer_file = "answer.json"
  # Create OpenAI client
  client = create_openai_client(new_api_key)

  # Load JSON files
  with open(user_answer_file, 'r', encoding='utf-8') as f:
      user_data = json.load(f)

  with open(provided_answer_file, 'r', encoding='utf-8') as f:
      provided_data = json.load(f)
  # Convert to list if single object
  if isinstance(user_data, dict):
    user_data = [user_data]

  if isinstance(provided_data, dict):
    provided_data = [provided_data]

  print(f"Loaded {len(user_data)} user answers and {len(provided_data)} provided answers")

  # Process with each model
  for model in models:
      all_results = []
      print(f"\nProcessing with {model}")

      for user_item, provided_item in tqdm(zip(user_data, provided_data), total=len(user_data)):
          # Format user instruction
          user_instruction = USER_INSTRUCTION.format(
              user_answer=user_item['answer'],
              #provided_answer=provided_item['answer']
              provided_answer = provided_item['answer']['value']['answers'][0]['text']
          ) + USER_FORMAT

          # Query the model
          result = query_model(client, model, SYS_BASE, user_instruction)
          result_json = json.loads(result)

          # Store results
          all_results.append({
              'id': user_item.get('id', ''),
              'question': user_item.get('question', ''),
              'model_name': model,
              'user_answer': user_item['answer'],
              'provided_answer': provided_item['answer'],
              'comparison_result': result_json['comparison_result'],
              'justification': result_json['justification'],
              'consistent_statements': result_json.get('consistent_statements', ''),
              'inconsistent_statements': result_json.get('inconsistent_statements', '')
          })

          time.sleep(0.1)

      # Save results to CSV
      results_df = pd.DataFrame(all_results)
      output_path = f"answer_comparison_results_{model}.csv"
      results_df.to_csv(output_path, index=False, encoding='utf-8')
      print(f"Results saved to {output_path}")

      # Save results to JSON
      json_output_path = f"answer_comparison_results_{model}.json"
      with open(json_output_path, 'w', encoding='utf-8') as f:
          json.dump(all_results, f, indent=2, ensure_ascii=False)
      print(f"Results saved to {json_output_path}")

      # Print summary
      print("\nSummary:")
      print(results_df['comparison_result'].value_counts())

if __name__ == "__main__":
    main()

