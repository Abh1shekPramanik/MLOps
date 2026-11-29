# TFDV Lab 1: Validating the Bank Marketing Dataset

## Overview

This lab uses TensorFlow Data Validation (TFDV), part of TensorFlow Extended (TFX), to check the quality of a dataset before it is used to train a model. The notebook `TFDV_Lab1_BankMarketing.ipynb` downloads the UCI Bank Marketing dataset, computes statistics for the training data, infers a schema from them, checks the evaluation data against that schema, fixes the problems it finds, and compares statistics for slices of the data.

The data is the [UCI Bank Marketing dataset](https://archive.ics.uci.edu/dataset/222/bank+marketing). It comes from phone marketing campaigns run by a Portuguese bank between May 2008 and November 2010, and each row is one client contact. The label `y` records whether the client subscribed to a term deposit. The lab uses `bank-full.csv`: 45,211 rows and 17 columns, separated by semicolons.

| Type | Columns |
|---|---|
| Numeric (7) | `age`, `balance`, `day`, `duration`, `campaign`, `pdays`, `previous` |
| Categorical (10) | `job`, `marital`, `education`, `default`, `housing`, `loan`, `contact`, `month`, `poutcome`, `y` |

`pdays` is the number of days since the client was last contacted in an earlier campaign. It is `-1` when the client was never contacted, which is the case for about 82% of rows.

The data is split 80/20 into training (36,168 rows) and evaluation (9,043 rows) sets. The file is sorted by date, so it is shuffled before splitting (`random_state=42`). Without shuffling, the evaluation set would contain only the most recent months.

To give TFDV something to find, the notebook adds 4 malformed rows to the evaluation set:

| Row | Problem |
|---|---|
| 1 | `age = 5`, impossible for a bank client |
| 2 | `age = 150`, impossible |
| 3 | `job` is missing |
| 4 | Values never seen in training: `job='influencer'`, `marital='widowed'`, `contact='whatsapp'` |

The notebook then works through these steps:

| Step | TFDV function | What it does |
|---|---|---|
| Training statistics | `generate_statistics_from_dataframe()`, `visualize_statistics()` | Computes count, missing, mean, std dev, zeros, min, median, max and histograms for every feature, and shows them in a Facets view |
| Schema | `infer_schema()`, `display_schema()` | Infers each feature's type, whether it is required, and the allowed values of each categorical feature |
| Eval vs. train | `visualize_statistics(lhs_statistics=..., rhs_statistics=...)` | Shows evaluation and training statistics side by side. The bad ages and the missing `job` are removed after this step |
| Anomalies | `validate_statistics()`, `display_anomalies()` | Checks the evaluation statistics against the schema and lists anything that doesn't match |
| Schema revision | `get_domain()`, `get_feature()`, `set_domain()` | Updates the schema using domain knowledge, then validates again |
| Slices | `slicing_util.get_feature_value_slicer()`, `generate_statistics_from_csv()` | Computes statistics separately for groups of rows, for example married vs. single clients |

The schema is revised as follows:

| Feature | Change | Why |
|---|---|---|
| `marital` | Add `widowed` to the allowed values | It is a real marital status |
| `job`, `contact` | Set `min_domain_mass = 0.9` | New categories may appear over time, so up to 10% unseen values are accepted instead of listing every possible value |
| `age` | Restrict to 18–95 | Impossible ages are caught automatically in future runs |

TFDV runs its computations on Apache Beam, so the same code scales from this small file to much larger datasets.

The environment used for this lab:

| Setting | Value |
|---|---|
| Machine | macOS, Apple Silicon (arm64) |
| Python | 3.12 |
| TensorFlow Data Validation | 1.21.0 |
| TensorFlow | 2.21.0 |
| Apache Beam | 2.78.0 |
| pandas | 2.3.3 |
| scikit-learn | 1.9.1 |
| JupyterLab | 4.6.6 |

## Project structure

```
TFDV_Lab1/
├── TFDV_Lab1_BankMarketing.ipynb   # this lab: TFDV on the Bank Marketing dataset
├── TFDV_Lab1.ipynb                 # original course lab: TFDV on the Census Income dataset
├── util.py                         # add_extra_rows() for the Census lab only
├── data/
│   ├── adult.data                  # Census dataset (original lab)
│   └── bank-full.csv               # Bank Marketing dataset (downloaded by the notebook)
├── bank_slice_sample.csv           # training set written out for slicing
├── slice_sample.csv                # same, for the Census lab
├── img/                            # images and screenshots used in the notebooks and this README
└── README.md
```

`data/bank-full.csv` is downloaded on the first run and reused after that. The notebook unzips the download in memory, so only the CSV is saved. `bank_slice_sample.csv` is rewritten every time the slicing cells run.

## Prerequisites

- Python 3.10–3.13. TFDV 1.21.0 does not support Python 3.14, and on Apple Silicon Macs only 1.21.0 and later can be installed.
- An internet connection for the first run, to download the dataset

## Setup

**1. Create a virtual environment in the lab folder**

```bash
cd TFDV_Lab1
python3.12 -m venv .venv
```

**2. Install the packages**

```bash
.venv/bin/pip install --upgrade pip
.venv/bin/pip install tensorflow-data-validation scikit-learn jupyterlab
```

## Running the notebook

**1. Start JupyterLab**

```bash
.venv/bin/jupyter lab
```

JupyterLab opens in your browser. If it doesn't, open the `http://localhost:8888/lab?token=...` link printed in the terminal.

**2. Open the notebook**

Double-click `TFDV_Lab1_BankMarketing.ipynb` in the file browser on the left. If asked for a kernel, choose **Python 3**.

**3. Run it**

Click **Run → Run All Cells**. The first run takes a little longer because it downloads the dataset.

**4. Stop JupyterLab**

When you're done, press **Ctrl + C** in the terminal and confirm with `y`.

## Validating the results

| Step | What you should see |
|---|---|
| Download and split | `data/bank-full.csv 4610348 bytes`, then `train: (36168, 17)  eval: (9043, 17)` |
| Training statistics | 7 numeric and 10 categorical features, 0% missing. `pdays` is mostly `-1`, `balance` and `duration` are skewed, and 11.6% of `y` is `yes` |
| Schema | 17 required features: numeric ones as `INT`, categorical ones as `STRING` with their allowed values |
| Eval vs. train | `age` ranges from 5 to 150 in eval vs. 18 to 95 in train, and `job` has a few missing values. Eval drops from 9,047 to 9,044 rows after cleaning |
| Anomalies | Three unexpected string values: `job` (influencer), `contact` (whatsapp) and `marital` (widowed) |
| Revised schema | `age` shows `min: 18; max: 95`, and validating again prints **No anomalies found.** |
| Slices | `marital_married` (21,804 rows), `marital_single` (10,221) and `marital_divorced` (4,143); then one `education_*_y_yes` slice per education level |

## Screenshots

**Training statistics**: Facets view of the 36,168 training rows, showing the numeric and categorical features

![Training statistics](img/train_statistics.png)

**Inferred schema**: types, presence and domains for the 17 features

![Inferred schema](img/schema.png)

**Eval vs. train**: side-by-side comparison before cleaning, with `age` ranging from 5 to 150 in the evaluation set

![Eval vs. train statistics](img/eval_vs_train.png)

**Anomalies**: the three unexpected string values found in the evaluation set

![Anomalies](img/anomalies.png)

**Revised schema**: `age` restricted to 18–95, followed by "No anomalies found."

![Revised schema and validation](img/no_anomalies.png)

**Slice comparison**: married vs. single clients

![Married vs. single slices](img/slice_marital.png)

**Two-feature slice**: subscribers with tertiary vs. primary education

![Education slices](img/slice_education.png)
