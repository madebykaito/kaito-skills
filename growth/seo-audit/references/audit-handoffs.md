# Audit handoffs and rechecks

| Finding | Follow-through |
|---|---|
| Crawl, redirect, or status errors | Use **site-crawlability** and re-fetch representative affected URLs |
| Blocked crawling, noindex, or canonical conflicts | Use **robots-txt**, **indexing**, or **canonical-tag** and inspect the production response and Search Console evidence |
| Sitemap submission or membership | Use **xml-sitemap** and verify the sitemap serves valid XML and lists only eligible canonical URLs |
| Mobile parity or field performance | Use **mobile-friendly** or **core-web-vitals** and record field and lab results separately |
| Titles, descriptions, headings, or JSON-LD | Use **page-metadata**, **heading-structure**, or **schema** and inspect the result for each changed template |
| Weak internal links, intent mismatch, or content gaps | Use **internal-links**, **content-optimization**, or **content-strategy** and check the specific target URLs and query clusters |
| Backlink risk or competitor link gaps | Use **backlink-analysis** to diagnose and **link-building** to plan acquisition |

Prioritize affected critical paths and templates before isolated refinements. Assign an owner and a recheck point to each fix. For routine monitoring, set a cadence based on deployment frequency, business impact, and crawl and reporting lag. Recheck directly after site migrations or changes to crawl directives, URL templates, or rendering.
