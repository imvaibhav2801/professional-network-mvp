# Architecture

## Initial approach
A modular monolith: one FastAPI application, separated into domain modules. This keeps deployment and development straightforward while preserving clear boundaries.

## Backend modules
- `core`: settings and application setup
- `profiles`: profile domain and schemas
- `discovery`: search and filters
- `matching`: embedding and ranking interfaces
- `connections`: requests and relationship state
- `messaging`: conversations and messages (later milestone)

## AI matching lifecycle
1. Validate public profile fields and user intent.
2. Build a normalized profile representation.
3. Generate and store an embedding.
4. Retrieve eligible candidates using semantic similarity.
5. Apply hard filters and ranking features.
6. Return recommendations with human-readable reasons.
7. Let the user initiate a connection.

Do not use protected or sensitive personal attributes for ranking. Add consent, visibility, deletion, and retention controls before production.

## Data model direction
Users, profiles, skills, interests, goals, connection_requests, connections, conversations, messages, profile_embeddings.

PostgreSQL is the source of truth. pgvector is an index for semantic retrieval, not a replacement for relational constraints.
