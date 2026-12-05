"""Helpers for 03_agnews_data_slicing.ipynb.

Kept separate from the parent folder's utils.py so this notebook does not need TensorFlow.
"""
import os
import re
import urllib.request

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

from snorkel.classification.data import DictDataLoader, DictDataset

AG_NEWS_URL = (
    "https://raw.githubusercontent.com/mhjabreel/CharCnn_Keras/master/data/ag_news_csv/{split}.csv"
)
DATA_DIR = "data/ag_news"
# AG News class ids: 1 World, 2 Sports, 3 Business, 4 Sci/Tech
BUSINESS, SCI_TECH = 3, 4


def _clean(s: str) -> str:
    """Undo the HTML/escape artifacts present in the raw AG News text."""
    s = (
        s.replace("\\", " ")
        .replace("#39;", "'")
        .replace("quot;", '"')
        .replace("#36;", "$")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
    )
    return re.sub(r"\s+", " ", s).strip()


def _read_raw(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, header=None, names=["category", "title", "description"])
    df = df[df.category.isin([BUSINESS, SCI_TECH])].copy()
    df["label"] = (df.category == SCI_TECH).astype(int)  # 1 = Sci/Tech, 0 = Business
    df["title"] = df.title.map(_clean)
    df["description"] = df.description.map(_clean)
    df["text"] = df.title + ". " + df.description
    return df[["title", "description", "text", "label"]]


def load_agnews_dataset(n_train: int = 3000, n_test: int = 1000, seed: int = 123):
    """Return (df_train, df_test) for a binary Sci/Tech (1) vs Business (0) task.

    On first call, downloads the AG News CSVs, keeps only the Business and
    Sci/Tech articles, subsamples them and caches the result in data/ag_news/.
    """
    train_path = os.path.join(DATA_DIR, f"train_{n_train}.csv")
    test_path = os.path.join(DATA_DIR, f"test_{n_test}.csv")

    if not (os.path.exists(train_path) and os.path.exists(test_path)):
        os.makedirs(DATA_DIR, exist_ok=True)
        for split, n, out in [("train", n_train, train_path), ("test", n_test, test_path)]:
            raw_path = os.path.join(DATA_DIR, f"raw_{split}.csv")
            if not os.path.exists(raw_path):
                urllib.request.urlretrieve(AG_NEWS_URL.format(split=split), raw_path)
            df = _read_raw(raw_path).sample(n, random_state=seed).reset_index(drop=True)
            df.to_csv(out, index=False)
            os.remove(raw_path)  # keep only the small subsample on disk

    return pd.read_csv(train_path), pd.read_csv(test_path)


def df_to_features(vectorizer, df, split):
    """Bag-of-words features as a dense numpy array, plus labels."""
    if split == "train":
        feats = vectorizer.fit_transform(df.text)
    else:
        feats = vectorizer.transform(df.text)
    return np.asarray(feats.todense(), dtype=np.float32), df["label"].values


def create_dict_dataloader(X, Y, split, **kwargs):
    """Wrap features/labels in a Snorkel DictDataLoader."""
    ds = DictDataset.from_tensors(torch.FloatTensor(X), torch.LongTensor(Y), split)
    return DictDataLoader(ds, **kwargs)


def get_pytorch_mlp(input_dim, hidden_dim, num_layers=2):
    """MLP that maps input_dim -> hidden_dim (the slice model's head_dim)."""
    layers, d = [], input_dim
    for _ in range(num_layers):
        layers.extend([nn.Linear(d, hidden_dim), nn.ReLU()])
        d = hidden_dim
    return nn.Sequential(*layers)
