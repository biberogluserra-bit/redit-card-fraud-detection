"""Reproduce fixed-configuration validation and test results from hourly kWh."""
import csv
import json
import os
import platform
import subprocess
from pathlib import Path
from time import perf_counter

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from lstm import experiment
from arayuz_guncelle import refresh

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sonuclar"
TRAIN, VALID = 6120, 1320


def metrics(y, pred):
    error = y - pred
    return [abs(error).mean(), np.sqrt(np.mean(error**2)),
            1 - np.sum(error**2) / np.sum((y-y.mean())**2)]


def write_rows(filename, headings, rows):
    with (OUT / filename).open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(headings)
        writer.writerows(rows)


def autoregression(y):
    windows = np.lib.stride_tricks.sliding_window_view(y, 25)
    features = np.column_stack((np.ones(len(windows)), windows[:, :24]))
    split = TRAIN - 24
    coef = np.linalg.lstsq(features[:split], windows[:split, 24], rcond=None)[0]
    return features[split:] @ coef


def main():
    y = np.loadtxt(ROOT / "ABR_2019.csv", skiprows=1)
    if y.shape != (8760,) or not np.isfinite(y).all():
        raise ValueError("Expected 8760 finite observations")
    OUT.mkdir(exist_ok=True)
    print("Training tree models...", flush=True)
    tree_run = subprocess.run(["node", str(ROOT / "trees.cjs")], input=json.dumps(y.tolist()),
                              text=True, capture_output=True, check=True)
    runs = json.loads(tree_run.stdout)
    for model, seed, func in [("Base", 0, lambda: y[TRAIN-1:-1]),
                              ("AR24", 0, lambda: autoregression(y))] + [
                                  ("LSTM", seed, lambda s=seed: experiment(y, s))
                                  for seed in (11, 22, 33, 44, 55)]:
        print(model, seed, flush=True)
        start = perf_counter()
        predictions = func()
        runs.append(dict(model=model, seed=seed, predictions=predictions, seconds=perf_counter()-start))

    detail, summary, columns, names = [], [], [], []
    for run in runs:
        pred = np.asarray(run["predictions"])
        if pred.shape != (2640,) or not np.isfinite(pred).all():
            raise ValueError("Invalid forecast")
        columns.append(pred)
        names.append(f"{run['model']}_{run['seed']}")
        for period, span in [("validation", slice(0,VALID)), ("test", slice(VALID,None))]:
            scores = metrics(y[TRAIN:][span], pred[span])
            detail.append([run["model"], run["seed"], period, *scores, run["seconds"]])
    for model in ("AR24", "Base", "LSTM", "Boost", "RF"):
        for period in ("validation", "test"):
            values = np.array([r[3:6] for r in detail if r[0]==model and r[2]==period])
            summary.append([model, period, len(values), *values.mean(axis=0)])
    write_rows("tahminler.csv", ["serideki_saat", "gercek_kWh", *names],
               zip(range(TRAIN+1, len(y)+1), y[TRAIN:], *columns))
    write_rows("tekrarlar.csv", ["model","tohum","donem","MAE","RMSE","R2","egitim_ve_tahmin_sn"], detail)
    write_rows("ozet.csv", ["model","donem","tekrar","MAE","RMSE","R2"], summary)
    observed = y[TRAIN+VALID:]
    ar = np.abs(observed-columns[names.index("AR24_0")][VALID:]).reshape(55,24)
    base = np.abs(observed-columns[names.index("Base_0")][VALID:]).reshape(55,24)
    write_rows("gunluk_hata.csv", ["test_gunu","AR24_MAE","referans_MAE"],
               zip(range(1,56), ar.mean(axis=1), base.mean(axis=1)))
    (OUT/"ortam.txt").write_text(f"{platform.platform()}\nCPU: {platform.processor()}\nPython {platform.python_version()}\nNumPy {np.__version__}\nNode {subprocess.check_output(['node','--version'],text=True).strip()}\n",encoding="utf8")
    refresh(ROOT)
    print("Results:", OUT)


if __name__ == "__main__":
    main()
