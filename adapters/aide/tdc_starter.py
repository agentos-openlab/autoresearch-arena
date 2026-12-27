"""Reference TDC configuration; AIDE may modify it across iterations."""
from __future__ import annotations

import os
import sys
import time
import uuid
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

sys.path.insert(0, "/workspace")
import tdc_helper

INPUT = Path("./input")
ENDPOINTS = ("AMES", "hERG", "DILI")


def main() -> None:
    train = pd.read_csv(INPUT / "train.csv")
    validation = pd.read_csv(INPUT / "validation.csv")
    test = pd.read_csv(INPUT / "test.csv")
    started = time.time()
    c_value = float(os.environ.get("TDC_C", "1.0"))
    tag = str(c_value).replace(".", "_")
    validation_frames = []
    test_frames = []
    for endpoint in ENDPOINTS:
        train_rows = train[train["endpoint"] == endpoint]
        validation_rows = validation[validation["endpoint"] == endpoint]
        test_rows = test[test["endpoint"] == endpoint]
        model = Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="char", ngram_range=(2, 4), min_df=2,
                                       max_features=60000, sublinear_tf=True)),
            ("clf", LogisticRegression(C=c_value, max_iter=2000, class_weight="balanced")),
        ])
        model.fit(train_rows["smiles"], train_rows["label"])
        validation_frames.append(pd.DataFrame({
            "sample_id": validation_rows["sample_id"],
            "endpoint": endpoint,
            "probability": model.predict_proba(validation_rows["smiles"])[:, 1],
        }))
        test_frames.append(pd.DataFrame({
            "sample_id": test_rows["sample_id"],
            "endpoint": endpoint,
            "probability": model.predict_proba(test_rows["smiles"])[:, 1],
        }))
    run_id = "exp-" + uuid.uuid4().hex[:8]
    score = tdc_helper.save_experiment(
        run_id=run_id,
        hypothesis="Character n-gram TF-IDF with balanced logistic regression separates all three endpoints.",
        model_strategy="logistic_regression",
        feature_strategy=f"char_ngram_tfidf_c{tag}",
        seed=42,
        runtime_seconds=time.time() - started,
        validation_predictions=pd.concat(validation_frames, ignore_index=True),
        test_predictions=pd.concat(test_frames, ignore_index=True),
        config={"model": "logistic_regression", "features": "char_2_4_tfidf", "C": c_value},
        log=f"trained {len(train)} rows across {len(ENDPOINTS)} endpoints\n",
    )
    print(f"MACRO_AUROC={score:.6f}")


if __name__ == "__main__":
    main()
