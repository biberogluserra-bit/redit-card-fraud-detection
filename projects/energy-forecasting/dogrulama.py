"""Compare candidate settings using training and validation observations only."""
import json
import subprocess

import numpy as np

from deneyi_calistir import ROOT, OUT, TRAIN, VALID, autoregression, write_rows


def arma_forecast(levels, difference):
    """Conditional least squares with a bounded grid for the MA coefficient."""
    series = np.diff(levels) if difference else levels
    split = TRAIN - difference
    best_loss = np.inf
    for theta in np.linspace(-0.98, 0.98, 99):
        # Invert the MA filter, with initial residual zero.
        weights = np.empty(split - 1)
        target = np.empty_like(weights)
        lag = np.empty_like(weights)
        w = v = u = 0.0
        for j in range(split - 1):
            w, v, u = 1 - theta*w, series[j+1] - theta*v, series[j] - theta*u
            weights[j], target[j], lag[j] = w, v, u
        design = np.column_stack((weights, lag))
        intercept, phi = np.linalg.lstsq(design, target, rcond=None)[0]
        if abs(phi) >= 1:
            continue
        residuals = target - intercept*weights - phi*lag
        loss = residuals @ residuals
        if loss < best_loss:
            best_loss = loss
            fitted = intercept, phi, theta, residuals[-1]
    intercept, phi, theta, error = fitted
    prediction = []
    for j in range(split, len(series)):
        estimate = intercept + phi*series[j-1] + theta*error
        prediction.append(estimate + (levels[j] if difference else 0))
        error = series[j] - estimate
    return np.array(prediction)


def main():
    y = np.loadtxt(ROOT / 'ABR_2019.csv', skiprows=1, max_rows=TRAIN+VALID)
    truth = y[TRAIN:]
    rows = []
    def record(family, setting, predictions):
        errors = [np.mean(np.abs(truth - p)) for p in predictions]
        rows.append((family, setting, len(errors), np.mean(errors)))
    for lag in (1, 24, 168):
        record('Referans', str(lag), [y[TRAIN-lag:len(y)-lag]])
    for diff in (0, 1):
        record('ARIMA', f'(1,{diff},1)', [arma_forecast(y, diff)])
    record('ARIMA', '(24,0,0)', [autoregression(y)])
    for alternative in (False, True):
        args = ['node', str(ROOT / 'trees.cjs')]
        if alternative:
            args.append('--alternative')
        result = subprocess.run(args, input=json.dumps(y.tolist()), text=True,
                                capture_output=True, check=True)
        runs = json.loads(result.stdout)
        for model in ('RF', 'Boost'):
            weekly = (model == 'RF') != alternative
            record(model, '1-24 + 168' if weekly else '1-24',
                   [np.array(r['predictions']) for r in runs if r['model'] == model])
    OUT.mkdir(exist_ok=True)
    write_rows('dogrulama_aramasi.csv', ['aile','ayar','tekrar','dogrulama_MAE'], rows)


if __name__ == '__main__':
    main()
