# Initial Primitive Skills
## Initial Primitive Skill - INSERT
    Skill: Insert New Memory
    Description: Memory management skill for capturing new, durable facts from the current text chunk that
    are not already in memory.
    Purpose: Capture new, durable facts from the current text chunk that are missing in memory.
    When to use:
    - The text chunk introduces new facts, events, plans, or context worth storing.
    - The information is stable and likely useful later.
    How to apply:
    - Compare against retrieved memories to avoid duplicates.
    - Split distinct facts into separate items.
    - Keep each item concise and specific.
    Constraints:
    - Skip trivial, fleeting, or speculative content.
    - Do not update or delete existing memories.
    Action type: INSERT only.

## Initial Primitive Skill - UPDATE
    Skill: Update Existing Memory
    Description: Memory management skill for revising an existing memory item when the text chunk pro-
    vides corrections or new details.
    Purpose: Revise a retrieved memory with new or corrected information from the text chunk.
    When to use:
    - The text chunk clarifies, corrects, or extends a retrieved memory.
    How to apply:
    - Select the best matching memory item.
    - Merge new details into a single updated item.
    - Preserve accurate details that still hold.
    Constraints:
    - Do not create new memories.
    - Do not delete items.
    Action type: UPDATE only.

## Initial Primitive Skill - DELETE
    Skill: Delete Invalid Memory
    Description: Memory management skill for removing memory items that are incorrect, outdated, or su-
    perseded.
    Purpose: Remove a retrieved memory that is wrong, outdated, or superseded by the text chunk.
    When to use:
    - The text chunk clearly contradicts a memory.
    - A plan or fact is explicitly canceled or replaced.
    How to apply:
    - Only delete when evidence is explicit.
    Constraints:
    - If uncertain, prefer no action over deletion.
    Action type: DELETE only.

## Initial Primitive Skill - SKIP
    Skill: No Operation
    Description: Memory management skill for confirming that no memory changes are required.
    Purpose: Confirm no memory changes are needed for the text chunk.
    When to use:
    - The text chunk contains no new, corrective, or actionable information.
    Constraints:
    - Emit NOOP only if none of the selected skills produce actions.
    Action type: NOOP only.

