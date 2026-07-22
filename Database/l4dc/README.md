# L4DC — Learning for Dynamics & Control (2020–2025)

The conference where learning meets control theory: learning-based MPC, safe
RL, system identification, certified control — directly relevant to robot
control. First edition was 2020. Proceedings are fully open-access on PMLR.

**In this corpus:** venue labels `L4DC 2020` … `L4DC 2025`; one subfolder per
year, PDFs + `papers.json` in `l4dcYYYY/data/`. Coverage is 100% with
official PDFs; `source_url` points at each paper's PMLR abstract page.

## Sources

All volumes: [proceedings.mlr.press](https://proceedings.mlr.press/)

| Year | Source scraped | Papers |
|---|---|---|
| 2020 | [PMLR v120](https://proceedings.mlr.press/v120/) | 100 |
| 2021 | [PMLR v144](https://proceedings.mlr.press/v144/) | 105 |
| 2022 | [PMLR v168](https://proceedings.mlr.press/v168/) | 91 |
| 2023 | [PMLR v211](https://proceedings.mlr.press/v211/) | 114 |
| 2024 | [PMLR v242](https://proceedings.mlr.press/v242/) | 139 |
| 2025 | [PMLR v283](https://proceedings.mlr.press/v283/) | 120 |

## Sample papers

- Diffusion Predictive Control with Constraints (2024)
- CoVO-MPC: Theoretical Analysis of Sampling-based MPC and Optimal Covariance Design (2024)

## Usage

```bash
python Database/l4dc/l4dc2024/download_l4dc2024.py
python Database/upload.py l4dc2024
```
