# AI prompts

## Record available in this session

The repository did not contain the historical prompts used to build the earlier account, section, lifecycle, and dashboard slices. They cannot be accurately reconstructed, so they are not presented as verbatim historical prompts. The prompts below are the user prompts retained in the current work session.

### Repository audit

**Prompt:** “study the entire repo and check what has been accomplished nd what need to be done now”

**What the assistant produced:** A repo-grounded inventory of completed and missing goals, including the uncommitted working-tree state and documentation gaps.

**Correction:** The initial audit did not run tests. During implementation the user selected automated tests for each slice, and the full suite was run after the feature work.

### Continue in sequence and complete documentation

**Prompt:** “continue sequentially and also make sure u complete all the readme and the docs folder”

**What the assistant produced:** A sequenced plan for Goals 6, 7, and 10, followed by a documentation completion pass.

**Correction:** Deployment scope was clarified by the user as postponed; hosting and live submission details remain outside this pass.

### Implementation

**Prompt:** “Please implement the plan.”

**What the assistant produced:** Server-side article discovery and pagination, editor bulk actions, calendar CSV, per-schedule overdue dismissal, focused tests, and completed README/docs content.

**Correction:** No incorrect code-generating response or earlier failed coding prompt is retained in this conversation record. This file does not invent one; the original requirement to document a bad historical prompt cannot be satisfied without that missing source history.

### Clarifying writer assignment permissions

**Prompt:** “i dont understand the writer architecture and the editor role in assigning the article make sure one article is assigned to atmax 2 writers”

**What the assistant found:** The existing project assigned writers to sections and stored one article author, but had no direct editor-to-article assignment feature.

**Correction from the user:** The primary author does not count toward the two assigned-writer limit, and directly assigned co-writers can edit. The implementation therefore allows up to two additional eligible writers, separately from the primary author.

## Future prompt logging

For future AI-assisted work, record the actual prompt, the result, and any correction here when the work happens. Do not backfill from memory.
