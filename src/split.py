"""Step 5: split clean.csv into train, test and a small hold-out set."""
import pandas as pd
from sklearn.model_selection import train_test_split

from src.config import CLEAN_CSV, TRAIN_CSV, TEST_CSV, HOLDOUT_CSV

SEED = 42
N_HOLDOUT = 5        # listings never used in training or testing, for the /predict demo
TEST_SIZE = 0.2


def split(clean_path=CLEAN_CSV) -> dict:
    df = pd.read_csv(clean_path)

    holdout = df.sample(n=N_HOLDOUT, random_state=SEED)
    rest = df.drop(holdout.index)
    train, test = train_test_split(rest, test_size=TEST_SIZE, random_state=SEED)

    train.to_csv(TRAIN_CSV, index=False)
    test.to_csv(TEST_CSV, index=False)
    holdout.to_csv(HOLDOUT_CSV, index=False)
    print(f"train={len(train)}  test={len(test)}  holdout={len(holdout)}")
    return {"train": str(TRAIN_CSV), "test": str(TEST_CSV), "holdout": str(HOLDOUT_CSV)}
