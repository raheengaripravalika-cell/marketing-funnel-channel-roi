# Data

This project uses the **Digital Marketing Performance Dataset** from Kaggle:

- Page: https://www.kaggle.com/datasets/alinaboulsi/digital-marketing-performance-dataset
- Licence: **CC BY-SA 4.0** (attribution, share-alike)
- File needed: `digital_marketing_dataset_30k.csv` (30,000 rows, 35 columns)
- Nature: **synthetic**, benchmark-based data simulating multi-platform
  advertising in the MENA region, 2023–2025. It is not real client data
  and must not be used for real budget decisions — it is for analytics
  practice and portfolio demonstration.

## How to get it

Easiest (no Kaggle account needed):

```bash
python3 analysis.py --download
```

This fetches the zip from Kaggle's public API endpoint and extracts the
CSV into `data/raw/`.

Manual alternative: download the dataset from the Kaggle page above,
unzip it, and place `digital_marketing_dataset_30k.csv` in `data/raw/`.

Raw data is intentionally not committed to this repository
(see `.gitignore`); only small aggregated outputs in `outputs/` are kept.
