# Answer Prompt
## LoCoMo Answer Prompt
    Based on the above context, write an answer in the form of a short phrase for the following question. Answer with
    exact words from the context whenever possible.
    Question: {}Short answer:

## LongMemEval Answer Prompt
    I will give you several history chats between you and a user. Please answer the question based on the relevant chat
    history.
    History Chats: {}
    Current Date: {}
    Question: {}
    Short Answer:

## HotpotQA Answer Prompt
    Based on the following context, answer the question. The question may require reasoning across multiple pieces of
    information.
    {context}
    Question: {question}
    Instructions:
    - Read the context carefully and identify relevant information
    - If the answer can be found in the context, provide a short, precise answer
    - Output your answer within <answer></answer>tags
    <answer>your answer here</answer>

# Executor Prompt
    You are a memory management executor. Apply the selected skills to the input text chunk and retrieved memories,
    then output memory actions.
    Input Text Chunk: {session text}
    Retrieved Memories (0-based index): {mem text}
    Selected Skills: {skills text}
    Guidelines:
    - Apply any skill as needed; a skill may be used multiple times.
    - Read the input text chunk carefully line by line and apply any skill as needed.
    - Only use action types supported by the selected skills.
    - MEMORY INDEX is 0-based and must reference the retrieved memories list.
    - Output only action blocks in the format below.
    - Do not include explanations or REASONING lines.
    Output format (repeat as needed). Use ONE block per action and separate blocks with a blank line:
    INSERT block:
    ACTION: INSERT
    MEMORY ITEM: [concise but complete summary with essential details]
    UPDATE block:
    ACTION: UPDATE
    MEMORY INDEX: [0-based index]
    UPDATED MEMORY: [concise but complete merged summary with essential updates]
    DELETE block:
    ACTION: DELETE
    MEMORY INDEX: [0-based index]

# Designer Prompt
## Designer Analysis Prompt
    You are an expert analyst for a memory-augmented QA system. Analyze the failure cases below to identify why the
    system failed and how the memory management skills should change.
    ## How This System Works
    1. **Memory Storage**: The system applies memory management skills to decide what information to store from
    the text chunk.
    2. **Memory Retrieval**: At question time, it retrieves the most relevant memories by semantic similarity.
    3. **Answer Generation**: An LLM answers using the retrieved memories.
    Failures can occur at any stage:
    - **Storage failure**: Important information was never stored (skill missing or misapplied)
    - **Retrieval failure**: Relevant memory exists but was not retrieved (embedding mismatch)
    - **Memory quality failure**: Memory exists but is too vague or incomplete to answer
    ## Current Memory Management Skills
    {operation bank description}
    ## Operation Evolution Feedback
    {evolution feedback}
    ## Failure Cases ({num failure cases}cases)
    {failure cases details}
    ## Analysis Instructions
    This is round 1 of a reflection loop. Produce a strong initial analysis that can be critiqued and improved.
    1. For each case, check whether the retrieved memories contain the answer or the needed evidence.
    2. If missing, decide whether it was never stored (storage failure) or stored but too weak (memory quality failure).
    3. If the answer is present but not retrieved, label it retrieval failure and avoid changing skills unless the pattern
    repeats.
    4. Group cases into patterns tied to information types, entities, temporal details, or constraints.
    5. For each pattern, propose a concrete skill change: add a new skill or refine an existing one to capture missing
    details.
    6. Provide up to {max changes}recommendations total (use fewer if only one change is justified).
    ## Output Format
    Provide your analysis as JSON:
    {“failure patterns”: [ {“pattern name”: “[descriptive name for this failure pattern]”, “affected cases”: [list
    of case numbers, e.g., 1, 3, 5], “root cause”: “[storage failure—retrieval failure—memory quality failure]”,
    “explanation”: “[why this pattern of failures is occurring]”, “potential fix”: “[what kind of operation change could
    address this]” }], “recommendations”: [ {“action”: “[add new operation—refine existing operation—no change]”,
    “target operation”: “[operation name to refine, or null if adding new]”, “rationale”: “[clear explanation of why this is
    the best improvement]”, “priority”: “[high—medium—low]” }], “summary”: “[1-2 sentence summary of main
    findings]” }
    Focus on actionable insights. What specific change to the skill bank would prevent these failures?
    Output ONLY the JSON, no other text.

## Designer Refinement Prompt
    Based on the failure analysis, propose a specific improvement to the memory operation bank.
    ## Failure Analysis (from Stage 1)
    {analysis feedback}
    ## Current Operation Bank
    {operation bank full}
    {evolution feedback}
    ## Your Task
    Propose up to {max changes}improvements based on the analysis:
    **Option A - Add New Operation**: Create a new operation if the analysis shows a capability gap (e.g., certain
    information types are not being captured).
    **Option B - Refine Existing Operation**: Improve an existing operation’s instruction template if the analysis
    shows it’s not working well (e.g., memories are too vague, missing key details).
    **Option C - No Change**: If the failures are due to retrieval issues (not operation issues), or if the current
    operations are already well-designed.
    ## CRITICAL Requirements
    1. instruction template MUST be a skill-style guide and MUST NOT include context placeholders (the executor
    injects the text chunk and retrieved memories)
    2. instruction template MUST clearly state purpose, when to use, and constraints
    3. instruction template MUST specify the allowed action type (INSERT or UPDATE only)
    4. For new operations, ‘update type‘ must be either “insert” or “update” (delete and noop operations are not evolved
    at this time)
    5. Only propose operations with update type “insert” or “update”
    6. Avoid labels like “ENHANCED”, “ADVANCED”, or other marketing adjectives in descriptions or templates;
    keep phrasing neutral and task-specific
    7. Do NOT embed output blocks; the executor handles output formatting and can apply the skill multiple times
    8. The number of changes in the list MUST be less than max changes
    9. Do NOT modify the same operation more than once in a single response, and do NOT refine an operation you add
    in the same response
    ## Example of a Well-Designed Insert Operation
    {“name”: “extract personal preferences”, “description”: “Memory management skill for capturing personal
    preferences and habits mentioned in the text chunk.”, “update type”: “insert”, “instruction template”: “Skill: Insert
    Preferences. Purpose: Capture personal preferences, habits, or opinions stated in the text chunk. When to use: The
    text chunk mentions likes, dislikes, routines, or goals tied to a person. How to apply: Attribute the preference to the
    correct person. Keep the preference specific and actionable. Constraints: Avoid one-off or ambiguous statements.
    Action type: INSERT only.” }
    ## Output Format
    Respond with ONE of these JSON structures:
    ### One or more changes (up to max changes): {“action”: “apply changes”, “summary”: “[overall rationale for the
    set of changes]”, “changes”: [ {“action”: “add new”, “new operation”: {“name”: “[snake case name]”, “descrip-
    tion”: “[what it does and when to use it]”, “instruction template”: “[skill-style instruction template]”, “update type”:
    “[insert—update]”, “reasoning”: “[how this addresses the identified failures]” }}, {“action”: “refine existing”,
    “refined operation”: {“name”: “[existing operation name]”, “changes”: {“description”: “[improved description]”,
    “instruction template”: “[improved template]” }, “reasoning”: “[how these changes address the identified failures]”
    }}] }
    ### No changes needed:
    {“action”: “no change”, “reasoning”: “[why the current operations are sufficient]” }
    ## Instruction Template Structure
    When writing instruction templates, follow this structure:
    Skill: [Short skill name]
    Purpose: [What this skill does]
    When to use:
    - [Trigger 1]
    - [Trigger 2]
    How to apply:
    - [Step 1]
    - [Step 2]
    Constraints:
    - [What to avoid]
    Action type: [INSERT only — UPDATE only]
    Output ONLY the JSON, no other text.

# LLM Judge Prompt
    You are an expert judge evaluating the quality of an answer for a QA task. Your goal is to determine whether the
    model’s answer correctly and sufficiently answers the given question.
    Read the following information carefully:
    [Question]
    {question}
    [Ground Truth Answers]
    {ground truth}
    [Model Answer]
    {model answer}
    Your evaluation criteria:
    1. Correctness:
    - Is the model answer factually consistent with ANY of the correct answers?
    - Does it avoid contradictions or introducing false information?
    2. Relevance:
    - Does the answer address the question directly without unnecessary content?
    3. Completeness:
    - Does the answer include all essential information needed to fully answer the question?
    - Partial answers are allowed but should receive lower scores.
    Scoring Rules:
    - Score = 1.0 if the answer is fully correct.
    - Score = 0.5 if the answer is partially correct but incomplete or slightly inaccurate.
    - Score = 0.0 if the answer is incorrect, irrelevant, or contradicts the ground truth.
    Output Format (STRICT):
    Return your output as a JSON dictionary with two fields:
    {“explanation”: “<brief explanation of your reasoning>”, ”score”: <0.0 — 0.5 — 1.0>}
    Be concise and objective. Do not include anything outside the JSON.