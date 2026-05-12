"""Designer Analysis + Refinement prompts (adapted from PRE-PROMPTS.md)."""

DESIGNER_ANALYSIS_SYSTEM = """You are an expert analyst for a self-evolving stock prediction AI.
Analyze the failure cases below to identify why the agent failed and \
what new analytical skill would help.
Output ONLY valid JSON."""

DESIGNER_ANALYSIS_TEMPLATE = """## Current Skill Bank
{skill_bank_description}

## Failure Cases ({num_cases} cases)
{failure_cases}

Identify:
1. Common failure patterns (direction errors, missing technical signals, macro blindness, etc.)
2. Which cluster of failures is most critical (highest frequency × lowest score)
3. What kind of new skill would address the root cause

Output JSON:
{{
  "failure_patterns": [
    {{
      "pattern_name": "<name>",
      "affected_cases": [<indices>],
      "root_cause": "<storage|retrieval|reasoning>",
      "explanation": "<why>",
      "potential_fix": "<skill type needed>"
    }}
  ],
  "recommendations": [
    {{
      "action": "add new",
      "rationale": "<why this skill>",
      "priority": "high|medium|low"
    }}
  ],
  "summary": "<1-2 sentences>"
}}"""

DESIGNER_REFINEMENT_SYSTEM = """You are creating a new stock analysis skill for an AI agent.
The skill must follow a strict template format and be directly applicable to \
Korean and US stock markets.
Output ONLY valid JSON."""

DESIGNER_REFINEMENT_TEMPLATE = """## Failure Analysis
{analysis_feedback}

## Current Skills
{current_skills}

## Web Search Findings
{web_findings}

Create ONE new skill to address the identified gap.

Output JSON:
{{
  "action": "apply changes",
  "summary": "<rationale>",
  "changes": [
    {{
      "action": "add new",
      "new_operation": {{
        "name": "<snake_case_name>",
        "description": "<what it does>",
        "instruction_template": "Skill: <Name>\\nPurpose: <what>\\nWhen to use:\\n- <trigger>\\nHow to apply:\\n- <step>\\nConstraints:\\n- <limit>\\nAction type: INSERT only.",
        "update_type": "insert",
        "reasoning": "<how this fixes the failures>"
      }}
    }}
  ]
}}"""
