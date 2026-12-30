# ADR-0001: Local-first with provider ports

- Status: Proposed
- Phase: 0 — Lab Foundations
- Date: 2026-12-28

## Context
<!-- TODO(you): What forces this decision? Think: data sensitivity of compliance docs,
     cost of running hundreds of eval LLM calls, the need to run on Bedrock / Azure AI Foundry / Vertex later. -->

## Decision
<!-- TODO(you): Which components sit behind a port (interface)? Which implementation ships first?
     Hint from PLAN.md: LLMClient, Embedder, VectorStore, Reranker. -->

## Alternatives considered
<!-- TODO(you): at least two. e.g. call Ollama directly everywhere; adopt LiteLLM / LangChain wrappers;
     go cloud-first. One line each on why not. -->

## Consequences
<!-- TODO(you): what gets easier, what gets harder? (e.g. one extra file per provider; embeddings
     from different providers are NOT interchangeable → switching Embedder means reindexing) -->

## Evidence to accept
<!-- TODO(you): what will prove this at phase end? e.g. "`rag doctor` passes and swapping
     `llm.model` in config.yaml changes the model with zero code change". -->
