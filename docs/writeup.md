# Technical Write-up

PolicyOps Copilot answers questions about internal policies (Markdown) and operational records
(JSON) with three AWS Strands agents: an Orchestrator and two specialists, the Policy Agent and the
Data Agent. Every answer has an Answer, a Reasoning and a Sources section, and says "not found"
instead of guessing. See [architecture.md](architecture.md) for diagrams.

## 1. Why did you split the work across these agents?

The two sources need different kinds of search. Policies are free text, so the question is "which
paragraph is relevant?", and the answer is ranked retrieval. Records are structured, so the
question is "which records match this condition?", and the answer is exact filtering. Each
specialist owns one source and has exactly one tool: the Policy Agent has `search_policies`, and
the Data Agent has `query_json`. That gives each one a short, focused prompt (how to write BM25
keywords, how to map a question to `dataset/field/value`) instead of one long prompt for everything.

The Orchestrator owns the user's question. It routes it (policy, data, both or neither), combines
the evidence and writes the final format. It has **no data tools**, only the two specialists,
wrapped as `@tool` functions (Strands' "Agents as Tools" pattern). So every fact in an answer must
come from a specialist, which makes grounding enforceable.

The split also made debugging possible. Each specialist has its own live check script, and the
Orchestrator logs every delegation, tool call and specialist answer. When question 4 failed, the
logs showed which agent was at fault (see section 3). A new agent is built for every call, so no
conversation history leaks between questions, and parallel specialist calls are safe.

The cost: a question that needs both sources takes about 6–10 LLM calls instead of 2–3, and a
little more latency. At this size a single agent with two tools would also work. The split is
about clear responsibilities, testability and the assignment's requirement, not about necessity.

## 2. How did you chunk the documents and why?

**One chunk per `##` section** (`core/chunker.py`). The policies are written as short numbered
sections, each holding one self-contained rule set ("4. Contractor Access"). A section is therefore
both a good retrieval unit and a natural citation. Each chunk keeps `chunk_id`
(`access_control#4`), `doc` (the policy title), `source` (the file name), `section` (the heading)
and `text`. That metadata travels with the chunk through the tool result into the Policy Agent's
`[doc, section]` citations and the final Sources. `###` subsections stay inside their parent, and
any text before the first heading becomes an "Overview" chunk instead of being dropped. The three
policies give 18 chunks.

I did not use fixed-size or overlapping chunks. They would cut rules in half and produce citations
like "characters 1200–1700", which a reader cannot check. With 1–2 page documents, sections are
small enough that no further splitting is needed. With longer sections I would split them by
paragraph, with a little overlap, and keep the section heading on every piece.

**Retrieval is BM25** (`rank_bm25`), built once in memory. The corpus is tiny and uses the same
vocabulary as the questions ("contractor", "prod-logs", "DPA"), BM25 needs no model or API calls,
and its scores are deterministic and explainable. The indexed text is title + heading + body, so
heading words count. Tokenizing lowercases the text, removes stopwords and trims plural "s".
Chunks with score 0 are dropped, so "nothing relevant" comes back as an empty list instead of
three random chunks. Nothing is saved to disk: rebuilding takes milliseconds, so the index can
never go stale. The JSON records use no embeddings at all, because exact filters do not need
similarity search.

## 3. How would you check that retrieval returns the right chunks?

On three levels, from cheap and deterministic to live:

1. **Unit tests with known answers** (`tests/test_retriever.py`, no LLM): "contractor production
   logs" must return `access_control#4` in the top 3, "vendor PII DPA" must rank
   `vendor_policy#3` first, and "parental leave" or a query made only of stopwords must return
   nothing. These run in milliseconds and catch tokenizer or index changes that break ranking.
2. **Specialist live checks** (`scripts/check_policy_agent.py`): the agent must actually call
   `search_policies` (counted from the `toolUse` blocks in `agent.messages`, not taken from the
   model's text), and the answer must cite the expected section.
3. **End-to-end checks** (`scripts/check_orchestrator.py`) on the README questions, plus two
   held-out questions that were never used as prompt examples. Each check covers the answer
   format, routing, required record IDs and citations.

The end-to-end level found a retrieval gap the unit tests missed. In question 4, the Policy Agent
searched `"vendor PII"` with `top_k=3`. "vendor" appears in about half the chunks, so BM25 gives it
little weight, and §4 (High-Risk Vendors) did not make the top 3. Logging each specialist's
question, tool calls and answer showed the gap. I fixed it in the prompts: the Orchestrator now
asks for all rules and names every relevant attribute ("depending on risk tier and DPA status"),
and the Policy Agent searches once per condition with `top_k=5`. The next failure looked the same
(an ID missing) but had a different cause: both rules were retrieved, yet the Orchestrator skipped
a record. That was fixed by splitting the work: first the rules, then one targeted data question
per rule.

With more time, I would turn level 1 into a labelled set of about 30 questions, each with its
correct chunk IDs, and track recall@k and MRR (how high the first correct chunk ranks) whenever
the tokenizer, chunking or `top_k` changes.

## 4. What is the biggest weakness of your solution, and how would you fix it with more time?

**The biggest weakness is that correctness depends on the LLM following its prompt, and it does
not always do so.** Three examples from testing:

- **Run-to-run variation.** Question 9 passed, failed on the next run (the wrong section reached
  the Orchestrator), then passed again. Temperature 0 reduces variation but does not remove it.
- **The LLM does the second filter.** `query_json` filters one field, as the assignment specifies.
  For two conditions the Data Agent queries one field and the model filters the rest. That works
  on 10–12 records but is a likely source of mistakes on larger results.
- **Citations depend on copying.** In question 6 the Reasoning uses Data Classification §4 ("all
  customer records are treated as PII"), but Sources does not list it. Nothing in the code checks
  that every claim has a source.

There are smaller weaknesses too. BM25 has no synonyms ("outside companies" will not match
"vendors"), and the prompt examples are close to questions 4 and 5. That is why questions 8 and 9
are kept separate as held-out questions.

**What I would do with more time, in order:**

1. **Structured output plus source validation.** Have the Orchestrator return a Pydantic object
   (`answer`, `reasoning`, `policy_sources`, `record_ids`). Strands supports this through
   `structured_output_model`. Then check in code that every cited record ID and section actually
   appeared in a specialist's tool results, and retry or flag the answer if not. This turns
   grounding from a prompt request into a check in code (the assignment's optional bonus).
2. **Filtering in code, not by the LLM.** Let `query_json` accept several field/value conditions,
   so two-condition questions are filtered deterministically.
3. **Evaluation at scale.** Move the check scripts into the Strands Evals SDK, keep fixed-rule
   checks (`Contains`, `ToolCalled`), add an LLM judge for faithfulness, and run each question
   several times to measure pass rates instead of a single pass or fail.
4. **Hybrid retrieval.** Combine BM25 with embeddings (for example Cohere embed) to cover
   synonyms, and cache the vectors keyed by a hash of each chunk's text.
5. **Date-aware checks.** Pass today's date to the agents so expiry rules (Access Control §6)
   can be applied. Grants G-008 and G-012 have already expired and are not flagged today.
