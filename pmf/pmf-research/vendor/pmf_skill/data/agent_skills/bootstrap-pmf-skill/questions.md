<!-- pmf-skill:generated v=0.1.0 -->

# Bootstrap question set

The bootstrap sub-skill drives this question set. Each block has:

- `id` — stable across releases.
- `prompt` — what to ask.
- `target_path` — JSON pointer into `pmf-skill.yaml`.
- `validation` — what makes the answer acceptable.
- `default_strategy` — how to derive a default when re-editing.

```yaml
- id: q-product-display-name
  prompt: "What is the user-facing name of the product?"
  target_path: "/product/display_name"
  validation: "1–80 chars; free-form."
  default_strategy: from_existing_config

- id: q-product-short-id
  prompt: "Pick a kebab-case short identifier (a–z, 0–9, hyphens) — the generated skill is named pmf-{short_id}."
  target_path: "/product/short_id"
  validation: "Matches ^[a-z][a-z0-9-]{1,31}$"
  default_strategy: from_existing_config

- id: q-product-value-prop
  prompt: "Write a one-line value proposition (≤ 280 chars)."
  target_path: "/product/value_prop"
  validation: "1–280 chars; one sentence."
  default_strategy: from_existing_config

- id: q-product-is-ai
  prompt: "Is this product primarily AI-related?"
  target_path: "/product/is_ai_product"
  validation: "true | false"
  default_strategy: from_methodology_default

- id: q-primary-segment
  prompt: "Name the primary target segment with id, display_name, and a 1-paragraph description."
  target_path: "/segments[0]"
  validation: "id matches kebab-case; display_name 1+ char; description ≤ 500 chars; locales[] populated."
  default_strategy: from_existing_config

- id: q-additional-segments
  prompt: "Add additional segments (0–7), each with id, display_name, is_primary=false, description, locales."
  target_path: "/segments[]"
  validation: "Total segments ≤ 8; exactly one is_primary=true."
  default_strategy: from_existing_config

- id: q-competitors
  prompt: "Name 0–12 named competitors with id and display_name. Optionally url and notes."
  target_path: "/competitors"
  validation: "ids are unique and kebab-case."
  default_strategy: from_existing_config

- id: q-regions
  prompt: "Which regions are in scope? Use GLOBAL or ISO-3166 alpha-2 codes."
  target_path: "/regions"
  validation: "Each entry matches GLOBAL | [A-Z]{2}"
  default_strategy: from_existing_config

- id: q-source-seeds
  prompt: "Seed the source registry with named starting sources (optional)."
  target_path: "/source_seeds"
  validation: "Each has id, source_type, url_or_locator."
  default_strategy: none

- id: q-collectors
  prompt: "Which collectors to include? Built-ins: communities, competitors, market-behavior, search-trends. Or custom-* with user_defined block for product-specific collectors."
  target_path: "/collectors"
  validation: "At least one collector; effective IDs (after rename_to) unique; rename_to does not collide with a built-in unless id is the same built-in."
  default_strategy: from_methodology_default
```
