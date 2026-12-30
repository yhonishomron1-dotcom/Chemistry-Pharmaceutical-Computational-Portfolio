# Chemistry, Pharmaceutical Sciences and Laboratory Engineering Portfolio

Eight Python projects using **synthetic data only**. They are demonstrators of method and judgement, not validated systems,
and nothing here is suitable for GxP, regulatory or safety decisions. Safety data in Project 8 are illustrative.

| # | Project | Entry point |
|---|---|---|
| 1 | Analytical chemistry data intelligence | `src/analytical.py` |
| 2 | Spectroscopy and materials characterisation | `src/spectroscopy.py` |
| 3 | Laboratory quality management system | `src/lqms.py` (`uvicorn lqms:app`, send `X-User` and `X-Role` headers) |
| 4 | Chemical process monitoring digital twin | `src/twin.py` |
| 5 | Materials characterisation and predictive analytics | `src/materials.py` |
| 6 | Biopharmaceutical process analytics | `src/bioprocess.py` |
| 7 | Pharmaceutical formulation and dissolution analytics | `src/dissolution.py` |
| 8 | Chemical safety and intelligence | `src/chemsafety.py` |

Setup: `pip install -r requirements.txt`. Everything: `python run_all.py` (tests, then figures, CSVs and the PDF).
Tests only: `python -m pytest -q`. Each project's `run()` returns its results and `make_figures()` writes plots to `outputs/`.
Known limits are listed in the PDF (section "Validation, testing and limitations").
