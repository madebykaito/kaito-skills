# JSON-LD modeling and verification

| Page or object | Model |
|---|---|
| Business and site identity | Use stable absolute IDs such as `https://example.com/#organization` and `https://example.com/#website`. Reference them from other templates. |
| Article | Mark up a single article and link its publisher and author by ID. Use a suitable collection or page model for an index. |
| Author profile | Use `ProfilePage` with the real `Person` as `mainEntity`, reusing the ID on articles. |
| Breadcrumb trail | Use the actual navigable path and absolute destination URLs. Omit dropdown labels that have no destination. |

Review Schema.org semantics and current search feature eligibility independently. Include only real objects, supported properties and values, and fields that match visible site content. Skip blocks with missing essential data. For shared nodes, centralize IDs in the source that renders public URLs and names.

Render `<script type="application/ld+json">` in initial HTML. When inserting serialized JSON into a script element, use `JSON.stringify(data).replace(/</g, '\\u003c')` with a renderer that preserves the serialized JSON. Avoid serializing JSON-LD into a meta tag. Test with an input string containing a closing script tag.

Fetch built or served HTML for representative templates and locales. Parse every JSON-LD block, expand graphs, and verify IDs, links, field parity, and the expected number of nodes. Inspect CMS plugins and template defaults for duplicate or mismatched objects. Validate semantics in [Schema Markup Validator](https://validator.schema.org/) and check supported Google features in the [Rich Results Test](https://search.google.com/test/rich-results).
