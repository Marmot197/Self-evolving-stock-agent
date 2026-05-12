"""Stock prediction Judge prompt (adapted from PRE-PROMPTS.md LLM Judge Prompt)."""

JUDGE_SYSTEM = """You are evaluating a stock market prediction made by an AI agent.
Be objective. Focus on whether the prediction direction was correct and whether \
the reasoning was sound given the information available at prediction time.
Output ONLY valid JSON."""

JUDGE_USER_TEMPLATE = """[User Query]
{question}

[Actual Market Outcome] (if available — training mode)
{ground_truth}

[Agent Prediction & Reasoning]
{model_answer}

Scoring rules:
- score=1.0: Direction correct AND reasoning is sound/specific
- score=0.5: Direction correct but reasoning thin, OR direction wrong but reasoning methodology is valid
- score=0.0: Direction wrong AND reasoning is poor/generic

failure_type (set to null if score=1.0):
- "direction_error": predicted wrong direction
- "reasoning_gap": direction ok but key factors missed
- "data_missing": insufficient data to make a call
- "unknown": other

Output:
{{"explanation": "<brief>", "score": <0.0|0.5|1.0>, "failure_type": "<type|null>"}}"""
