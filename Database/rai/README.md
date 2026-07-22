# RAI Institute — Boston Dynamics AI Institute papers (collection)

Papers from the RAI Institute (founded by Marc Raibert; formerly the Boston
Dynamics AI Institute): athletic intelligence, whole-body manipulation,
contact-rich planning, residual RL. A small but focused collection (~43
papers, 37 with findable PDFs).

**In this corpus:** venue labels `RAI Institute <year>`; PDFs + `papers.json`
in `data/<publication-year>/`.

## Sources

Listing: [rai-inst.com/resources/papers](https://rai-inst.com/resources/papers/)

The listing paginates via JavaScript, so the script discovers paper detail
pages from the site's Yoast sitemap
([resources-sitemap.xml](https://rai-inst.com/resources-sitemap.xml)) instead,
then pulls each page's arXiv (preferred) or direct PDF link.

## Sample papers

- A Survey of Robotic Language Grounding: Tradeoffs between Symbols and Embeddings (2024)
- Accelerating Residual Policy Learning with Uncertainty Estimation (2026)

## Usage

```bash
python Database/rai/download_rai.py
python Database/upload.py rai
```
