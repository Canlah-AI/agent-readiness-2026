# Agent-Readiness of 50 Cross-Border DTC Brands (2026)

Open dataset · CC BY 4.0 · published by **[Canlah AI](https://canlah.ai)** (CANLAH AI PTE. LTD., Singapore)

**This version (v1.1):** https://doi.org/10.5281/zenodo.25269575 · **All versions (concept DOI):** https://doi.org/10.5281/zenodo.22103177

> **v1.1 (2026-12-16) — corrected re-run.** `dataset.csv` now holds the re-measurement of
> **2026-11-09** with collection script v2. The August 2026 script turned "could not measure" into
> "absent" (it read only the first 260 KB of each page, was rate-limited by Shopify product pages,
> and recorded failures as `false`). v2 records failures as `unknown`, which is counted in neither
> the numerator nor the denominator. The August file is kept unchanged as `dataset_2026-08-11.csv`.
> See the changelog below. v1.0.2 withdrew two earlier claims; see [ERRATUM.md](ERRATUM.md).

**Repository:** https://github.com/Canlah-AI/agent-readiness-2026
**Mirror (Hugging Face):** https://huggingface.co/datasets/CanlahAI/agent-readiness-2026
**Sample frame:** 50 Chinese-origin cross-border DTC brands with US-facing storefronts. Headline
figures use the **47 brands reachable at the August 2026 collection** (`in_47_frame = true`).
Purposive sample; do not project onto DTC brands generally.

## The finding (re-run 2026-11-09, script v2)

| Signal | Count | Denominator |
|---|---|---|
| UCP manifest served | **25 / 45** (55.6%) | 45 measurable (2 returned 403) · 25 / 47 = 53.2% |
| …of those issued by Shopify | **25 / 25** | manifest body cites `*.myshopify.com` (re-verified 2026-09-01) |
| Agent-payments endpoint | 0 / 45 | 45 measurable |
| MCP endpoint | 1 / 45 | 45 measurable |
| `llms.txt` | 29 / 47 (61.7%) | 47 |
| Organization schema on homepage | 33 / 45 (73.3%) | 45 measurable |
| Product schema, sampled product page | **23 / 29 (79.3%)** | 29 measurable, **18 unknown** |
| Review schema, sampled product page | 10 / 29 (34.5%) | 29 measurable, 18 unknown |
| FAQ schema, sampled product page | 9 / 29 (31.0%) | 29 measurable, 18 unknown |
| `robots.txt` names any AI crawler | 6 / 47 (12.8%) | 47 (2 of the 6 block at least one) |

All 25 UCP manifests were on version `2026-08-25` at the re-run.

**Why 18 product pages are unknown:** 16 homepages exposed no product link the script could follow
(`pdp_unknown_reason`), 2 homepages returned HTTP 403 (Insta360, Bambu Lab). They are marked
`unknown` — we did not guess.

## Files

| File | |
|---|---|
| `dataset.csv` | **v1.1.** 50 rows × 25 columns from the 2026-11-09 re-run. Values `true` / `false` / `unknown`. New columns: `in_47_frame`, `checked_at`, `pdp_unknown_reason`. |
| `results-2026-11-09-0401.json` | Raw output of the re-run (2026-11-09 04:01–04:05 +08:00, Singapore), incl. per-endpoint notes and attempt counts. |
| `agent_readiness_audit_v2.py` | Collection script v2 that produced the JSON. |
| `dataset_2026-08-11.csv` | The August 2026 file from v1.0.0–v1.0.2, unchanged (byte-identical). Known undercount on the product-page columns. |
| `verify_ucp_issuer.sh` | Re-runs the UCP issuer check with nothing but `curl`. |
| `ERRATUM.md` | The v1.0.2 withdrawal. |
| `LICENSE` | CC BY 4.0 |

## Method

- Unauthenticated HTTP requests only. `/.well-known/ucp`, agent-payments, `llms.txt`, ai-plugin,
  MCP, `robots.txt`, the homepage, and one product page found from homepage links.
- Content-validated: soft-404s and invalid JSON are rejected.
- v2 reads the full page (no 260 KB cap), retries rate-limited requests, and records any request it
  could not complete as `unknown`.

## Limits — read these before citing

- **n = 50, purposively sampled.** Not random. Do not project onto DTC generally.
- **Single point in time, single region** (Singapore, 2026-11-09 04:01–04:05 +08:00).
- **One sampled product page per storefront**, not a catalogue scan. 18 of 47 product-page values are
  unknown; product-page percentages are over the 29 that could be measured.
- **August and November figures are not a trend.** The difference on the product-page columns comes
  mostly from the script fix, not from brands changing their sites. Do not read 9/47 → 23/29 as growth.
- A supplementary pass (product pages found via sitemap / `products.json` for 5 of the 18) gave
  Product 27/34 and Review 14/34. It is **not** in `dataset.csv`; the headline stays 23/29.
- That Shopify default themes explain most of the Product schema is an inference, not verified.
- **Presence of a file is not quality of a file.**
- This measures what a storefront *exposes*. It does **not** measure whether any AI agent used it,
  and contains no consumer, traffic, order or ChatGPT placement data.

## Changelog

- **v1.1 (2026-12-16)** — `dataset.csv` replaced with the 2026-11-09 re-run (script v2); `unknown`
  replaces failed measurements; added the raw JSON and the v2 script; August file kept as
  `dataset_2026-08-11.csv`. Product schema 9/47 → 23/29, Review 4/47 → 10/29, FAQ 3/47 → 9/29,
  `llms.txt` 26/47 → 29/47, Org schema 23/47 → 33/45. UCP set, agent-payments, MCP and robots
  unchanged.
- **v1.0.2 (2026-09-01)** — withdrew "3 manifests gone / ~12% churn" (verification script probed the
  wrong path). No collected value changed. See ERRATUM.md.
- **v1.0.1 (2026-09-01)** — verification script fix.
- **v1.0.0 (2026-08-21)** — first release, collected 2026-08-11.

## Cite

```
Pang, H. (2026). Agent-Readiness of 50 Cross-Border DTC Brands (v1.1). Canlah AI. Dataset.
https://doi.org/10.5281/zenodo.25269575
```

```bibtex
@misc{canlah_ai_2026_agent_readiness,
  title   = {Agent-Readiness of 50 Cross-Border DTC Brands},
  author  = {Pang, Haoyang and {Canlah AI}},
  year    = {2026},
  version = {1.1},
  note    = {Dataset, CC BY 4.0},
  doi     = {10.5281/zenodo.25269575},
  url     = {https://doi.org/10.5281/zenodo.25269575}
}
```

Found an error? Write to admin@canlah.ai — corrections get a dated changelog entry, not a silent edit.
