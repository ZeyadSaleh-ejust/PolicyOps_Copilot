# Architecture

PolicyOps Copilot uses three Strands agents. The Orchestrator talks to the user; the two specialist
agents are wrapped as tools of the Orchestrator ("Agents as Tools"), and each specialist has
exactly one Python `@tool` over the data it owns.

## Components

```mermaid
flowchart TD
    U([User / CLI<br/>policyops-copilot]) -->|question| O

    subgraph ORCH[Orchestrator Agent]
        O[LLM + ORCHESTRATOR_PROMPT<br/>route · combine · Answer / Reasoning / Sources]
    end

    O -->|"ask_policy_agent(question)"| PW["@tool ask_policy_agent<br/>builds a new Policy Agent"]
    O -->|"ask_data_agent(question)"| DW["@tool ask_data_agent<br/>builds a new Data Agent"]

    subgraph PA[Policy Agent]
        P[LLM + POLICY_AGENT_PROMPT]
    end
    subgraph DA[Data Agent]
        D[LLM + DATA_AGENT_PROMPT]
    end

    PW --> P
    DW --> D

    P -->|"search_policies(query, top_k)"| SP["@tool search_policies"]
    D -->|"query_json(dataset, field, value)"| QJ["@tool query_json"]

    SP --> IDX["BM25 index<br/>one chunk per ## section<br/>built once, in memory"]
    IDX --> MD[(data/policies/*.md)]
    QJ --> REC[record filter<br/>validated dataset + field]
    REC --> JS[(data/records/*.json)]

    SP -.->|"chunks: doc, section, text, score"| P
    QJ -.->|"records with vendor_id / grant_id"| D
    P -.->|"findings cited as [doc, section]"| O
    D -.->|"one line per record, ID first"| O
    O -.->|"Answer · Reasoning · Sources"| U
```

Solid arrows are calls; dotted arrows are the evidence coming back. Source information is never
stored on the side: it travels **inside** each result (chunk metadata, then `[doc, section]`
citations; record IDs, then `V-xxx` / `G-xxx` in the text), so the Orchestrator can copy it into
Sources.

## Request lifecycle: a question that needs both sources

"Which vendors receive PII in violation of the vendor policy?"

```mermaid
sequenceDiagram
    actor U as User
    participant O as Orchestrator
    participant P as Policy Agent
    participant D as Data Agent
    participant SP as search_policies
    participant QJ as query_json

    U->>O: question
    Note over O: compliance question: rules first, then one targeted data question per rule
    O->>P: What rules apply to vendors receiving PII, depending on risk tier and DPA status?
    P->>SP: "DPA", top_k=5 / "risk tier", top_k=5
    SP-->>P: Vendor Policy §3, §4, ...
    P-->>O: rules cited as [Third-Party and Vendor Policy, 3. ...], [..., 4. ...]
    par one targeted question per rule (run concurrently)
        O->>D: Which vendors receive PII and have dpa_signed false?
        D->>QJ: vendors / data_access / PII
        QJ-->>D: V-001, V-002, V-004, V-005, V-009
        D-->>O: V-004, V-009 (filtered by dpa_signed)
    and
        O->>D: Which vendors receive PII and have risk_tier high?
        D->>QJ: vendors / data_access / PII
        QJ-->>D: same 5 records
        D-->>O: V-005 (filtered by risk_tier)
    end
    O-->>U: Answer: V-004, V-009, V-005 · Reasoning · Sources: §3, §4, V-004, V-009, V-005
```

## Layers

| Layer | Files | Knows about | Tested by |
|---|---|---|---|
| Core logic | `core/chunker.py`, `core/retriever.py`, `core/records.py` | files and data only (no Strands, no LLM) | `pytest` unit tests |
| Tools | `tools/policy_tools.py`, `tools/data_tools.py` | core + Strands `@tool` (docstring = what the LLM reads) | `pytest` (called directly, no LLM) |
| Agents | `agents/policy_agent.py`, `agents/data_agent.py`, `agents/orchestrator.py`, `agents/prompts.py` | tools + model + prompts | live checks in `scripts/` |
| Interface | `cli.py`, `llm.py`, `config.py` | provider choice, logging, user I/O | manual runs, README outputs |

Dependencies point one way only (interface → agents → tools → core), so each layer can be tested
without the layers above it.

## Design decisions

- **Orchestrator has no data tools.** It can only delegate, so every fact in an answer must come
  from a specialist.
- **A new specialist per call, a new Orchestrator per question.** No conversation history is shared,
  so evidence from one question cannot leak into another, and concurrent calls are safe.
- **Fixed "not found" lines** (`NO RELEVANT POLICY FOUND`, `NO MATCHING RECORDS`) give the
  Orchestrator an unambiguous signal instead of a vague reply it might misread as evidence.
- **One provider factory** (`llm.py`): every agent gets its model from `build_model()`, so switching
  between Cohere and Ollama is a `.env` change.
- **Errors do not crash the flow.** `query_json` returns a bad dataset/field as an error message the
  model can retry; a failed specialist returns an error string to the Orchestrator.
