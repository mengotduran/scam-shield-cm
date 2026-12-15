"""Load the labelled messages from data/ into one table.

Files and columns are described in LABELLING.md.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

# src/scamshield/data.py -> the repository root is two folders up.
DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_messages(data_dir: Path = DATA_DIR, include_unsure: bool = False) -> pd.DataFrame:
    """Every message in data/real/*.csv and data/scam/*.csv as one DataFrame.

    Adds a `file` column (where the row came from) and `is_scam` (True for
    scams). Unsure messages are left out unless `include_unsure` is True,
    because they are kept out of training and testing.
    """
    data_dir = Path(data_dir)
    files = sorted(data_dir.glob("real/*.csv")) + sorted(data_dir.glob("scam/*.csv"))
    if include_unsure and (data_dir / "unsure.csv").exists():
        files.append(data_dir / "unsure.csv")
    if not files:
        raise FileNotFoundError(f"No labelled CSV files found in {data_dir}")

    frames = []
    for f in files:
        # keep_default_na=False keeps empty cells as "" instead of NaN
        df = pd.read_csv(f, dtype=str, keep_default_na=False)
        df["file"] = str(f.relative_to(data_dir))
        frames.append(df)

    messages = pd.concat(frames, ignore_index=True)
    messages["is_scam"] = messages["label"] == "scam"
    return messages
