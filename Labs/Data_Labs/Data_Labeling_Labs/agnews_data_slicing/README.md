# Data Labeling Lab: Snorkel Data Slicing on AG News

## Overview

This lab uses [Snorkel](https://snorkel.ai/) **slicing functions** to find the parts of a dataset where a model performs badly, and to try to fix them.
A model can score well overall while failing on a subset of the data that matters.
Slicing makes those subsets visible.
The notebook `03_agnews_data_slicing.ipynb` follows the same steps as the course's `03_spam_data_slicing_tutorial.ipynb` (in the parent folder), but uses news articles instead of YouTube spam comments:
1. Write slicing functions.
2. Measure model performance on each slice.
3. Train a slice-aware model.

The data is the [AG News dataset](http://groups.di.unipi.it/~gulli/AG_corpus_of_news_articles.html).
It contains news articles labeled with one of four topics: World, Sports, Business and Sci/Tech.
The version used here has 120,000 training and 7,600 test articles, split evenly across the four topics.

Snorkel's `SliceAwareClassifier` only supports **binary** classification, so the lab keeps two topics:

| Label | Topic | Articles available (train / test) |
|---|---|---|
| `1` | Sci/Tech | 30,000 / 1,900 |
| `0` | Business | 30,000 / 1,900 |

These two topics are the hardest to tell apart, because tech companies are also businesses.
"Google's quarterly profit beats estimates" is labeled Business, while "Google launches a new search tool" is Sci/Tech.

Each row has three columns: `title`, `description` and `label`.
The model reads `text`, which is the title and description joined together.
The raw text contains HTML leftovers such as `#39;` (an apostrophe), `#36;` (a `$` sign) and `\`, and these are cleaned when the data is loaded.

To keep the lab fast and close in size to the spam tutorial, it uses a random sample (`seed=123`):
* 3,000 training articles, 50% Sci/Tech
* 1,000 test articles, 51% Sci/Tech

As in the spam slicing tutorial, the training set uses the true labels.
In a real pipeline, those labels would come from labeling functions or from people labeling by hand.

The notebook defines six slicing functions (SFs):

| Slice | Type | Rule | Train / test articles | Sci/Tech share (test) |
|---|---|---|---|---|
| `short_text` | heuristic | Fewer than 25 words | 228 / 71 | 75% |
| `keyword_google` | keyword list | Names a big tech company (Google, Microsoft, IBM, Intel, …) | 654 / 238 | 78% |
| `money_amount` | regex | `$` amounts, "million", "billion" | 421 / 141 | 25% |
| `merger_acquisition` | regex | "acquire", "merger", "buyout", "takeover", "deal" | 207 / 72 | 22% |
| `reuters_source` | keyword | Mentions Reuters, as a check on where the data came from | 369 / 108 | 25% |
| `textblob_subjective` | preprocessor + heuristic | TextBlob subjectivity > 0.5 | 661 / 203 | 51% |

The notebook then works through these steps:

| Step | Snorkel / library function | What it does |
|---|---|---|
| Load data | `agnews_utils.load_agnews_dataset()` | Downloads AG News, keeps Business and Sci/Tech, cleans the text, samples 3,000 / 1,000 articles and caches them |
| First slice | `@slicing_function()`, `slice_dataframe()` | Defines `short_text` and shows the articles in it |
| Baseline model | `CountVectorizer`, `LogisticRegression` | Bag-of-words features (top 2,000 words, English stop words removed) and logistic regression with `C=0.01` |
| Slice matrix | `PandasSFApplier.apply()` | Runs every SF and records which articles belong to which slice |
| Monitor slices | `Scorer.score_slices()` | Reports F1 and accuracy overall and for each slice. F1 is measured with Sci/Tech as the positive class |
| More slices | `SlicingFunction(resources=...)`, `@preprocessor` | Keyword, regex and TextBlob-based SFs |
| Fair baseline | PyTorch MLP | The same network as the slice model (2,000 → 128 → 128 → 2), trained without slices |
| Slice-aware model | `SliceAwareClassifier`, `make_slice_dataloader()`, `Trainer.fit()` | Adds a membership head and an expert head for each slice, and combines the expert heads with attention |
| Compare | `slice_model.score_slices()`, matplotlib | Per-slice F1 table and bar chart for all three models |
| Check over seeds | 5 seeds | Retrains the MLP and the slice-aware model 5 times and reports the mean and standard deviation of F1 per slice |

The neural models train for 3 epochs, with learning rate 1e-3 and batch size 64.
In a sweep over 5 seeds, longer training (10–40 epochs) made the small finance slices worse through overfitting.

### Key findings

| Finding | Evidence |
|---|---|
| Overall F1 hides weak slices | Logistic regression scores 0.870 overall but 0.500 on `reuters_source`, 0.629 on `merger_acquisition` and 0.647 on `money_amount` |
| One run is misleading | With seed 123, the slice-aware model beats the plain MLP on every slice by 2–4 F1 points |
| Over 5 seeds, the gain shrinks to one slice | `keyword_google` +0.017 F1 (standard deviation about 0.009). `short_text` +0.007. Overall −0.001 |
| Finance slices don't improve | `money_amount` −0.005, `merger_acquisition` −0.024, `reuters_source` −0.025. Only about 50–100 of the 200–400 training articles in these slices are Sci/Tech, which is too little to learn from |

The environment used for this lab:

| Setting | Value |
|---|---|
| Machine | macOS, Apple Silicon (arm64) |
| Python | 3.12.16 |
| Snorkel | 0.10.0 |
| PyTorch | 2.15.0 |
| pandas | 3.1.2 |
| NumPy | 2.5.5 |
| scikit-learn | 1.9.1 |
| TextBlob | 0.20.1 |
| matplotlib | 3.11.2 |

## Project structure

```
agnews_data_slicing/
├── 03_agnews_data_slicing.ipynb   # this lab: data slicing on AG News
├── agnews_utils.py                # data loading, features, dataloaders and MLP
├── requirements.txt               # packages for this lab
├── data/
│   └── ag_news/
│       ├── train_3000.csv         # training sample (created on first run)
│       └── test_1000.csv          # test sample (created on first run)
├── img/                           # images and screenshots used in this README
└── README.md
```

This folder sits inside the course's Data Labeling lab. The parent folder holds the original spam notebooks (`01_spam_tutorial`, `02_spam_data_augmentation_tutorial` and `03_spam_data_slicing_tutorial`) and their data. Nothing in this folder depends on them.

On the first run, `load_agnews_dataset()` downloads the full AG News CSVs (about 31 MB), saves the 3,000 / 1,000 sample to `data/ag_news/` and deletes the full files.
Later runs read only the small cached files.
To use a different sample size, change `n_train` / `n_test`. Each size is cached under its own file name.

## Prerequisites

- Python 3.11 or later. Snorkel 0.10.0 and PyTorch 2.15.0 require at least 3.11. This lab was tested with 3.12.
- An internet connection for the first run, to download the dataset

## Setup

**1. Create a virtual environment in the lab folder**

```bash
cd agnews_data_slicing
python3.12 -m venv .venv
```

**2. Install the packages**

```bash
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

Unlike the spam notebooks, this lab does not use the parent folder's `utils.py`, so TensorFlow is not needed.

## Running the notebook

**1. Open it**

- **VS Code:** open `agnews_data_slicing/03_agnews_data_slicing.ipynb`, click **Select Kernel** in the top-right corner and choose **.venv (Python 3.12)**.
- **JupyterLab:** from `agnews_data_slicing/`, run `.venv/bin/jupyter lab`, then double-click `03_agnews_data_slicing.ipynb` in the file browser on the left.

**2. Run it**

Click **Run All**. The whole notebook takes about 10 seconds on a laptop CPU. The first run takes a little longer because it downloads the dataset.

**3. Stop JupyterLab** (if you used it)

Press **Ctrl + C** in the terminal and confirm with `y`.

## Validating the results

| Step | What you should see |
|---|---|
| Load data | `train: 3000  test: 1000`, then `Sci/Tech share  train: 0.50  test: 0.51` |
| First slice | `71 test articles in slice` for `short_text` |
| Features | `((3000, 2000), (1000, 2000))` |
| Baseline model | `Test F1: 87.0%   Accuracy: 86.5%` |
| Slice sizes | The train / test counts in the slice table above, for example `keyword_google` 654 / 238 |
| Baseline slice scores | F1 of 0.870 overall, 0.500 for `reuters_source`, 0.629 for `merger_acquisition` and 0.647 for `money_amount` |
| Plain MLP | F1 of 0.852 overall |
| Slice-aware model | F1 of 0.875 overall and 0.898 for `keyword_google` (seed 123) |
| 5-seed summary | Δ mean of +0.017 for `keyword_google`, about 0 overall, and negative for the three finance slices |

PyTorch results can differ slightly between machines and versions, so the neural-model numbers may vary in the third decimal place.
The logistic regression numbers should match exactly.

## Screenshots

**Sample articles**: five training articles with their labels

![Sample articles](img/sample_articles.png)

**Short-text slice**: the first slicing function and the articles it selects

![Short-text slice](img/slice_short_text.png)

**Merger slice**: the same kind of story appears with both labels

![Merger and acquisition slice](img/slice_merger_examples.png)

**Slice sizes**: how many articles fall in each slice, and the Sci/Tech share in each

![Slice sizes](img/slice_sizes.png)

**Baseline slice scores**: logistic regression scores 0.87 F1 overall but much lower on the finance slices

![Logistic regression slice scores](img/baseline_slice_scores.png)

**Model comparison**: per-slice F1 for logistic regression, the plain MLP and the slice-aware model

![Per-slice F1 comparison](img/slice_f1_comparison.png)

**5-seed summary**: mean and standard deviation of F1 per slice for the plain MLP and the slice-aware model

![Five-seed summary](img/seed_summary.png)
