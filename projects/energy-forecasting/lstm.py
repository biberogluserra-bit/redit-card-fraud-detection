"""NumPy LSTM ile 24 saatlik geçmişten tek adım tahmin."""
import numpy as np
TRAIN, WINDOW, HIDDEN = 6120, 24, 8
EPOCHS, BATCH, RATE = 20, 128, 0.003


def forward(x, params):
    weights, bias, head, offset = params
    h = np.zeros((len(x), HIDDEN))
    cell = np.zeros_like(h)
    cache = []
    for value in x.T:
        inputs = np.column_stack((value, h))
        gates = inputs @ weights + bias
        i, f, o = np.split(1 / (1 + np.exp(-np.clip(gates[:, :3*HIDDEN], -50, 50))), 3, axis=1)
        g = np.tanh(gates[:, 3*HIDDEN:])
        prev = cell
        cell = f * prev + i * g
        activated = np.tanh(cell)
        h = o * activated
        cache.append((inputs, i, f, o, g, prev, activated))
    return h @ head + offset, h, cache


def gradients(x, target, params):
    pred, h, cache = forward(x, params)
    weights, bias, head, offset = params
    error = 2 * (pred - target) / len(x)
    dw, db = np.zeros_like(weights), np.zeros_like(bias)
    dh = error[:, None] * head
    dc = np.zeros_like(h)
    for inputs, i, f, o, g, prev, act in reversed(cache):
        dc += dh * o * (1 - act**2)
        dz = np.column_stack((dc*g*i*(1-i), dc*prev*f*(1-f),
                              dh*act*o*(1-o), dc*i*(1-g**2)))
        dw += inputs.T @ dz
        db += dz.sum(axis=0)
        dh = dz @ weights[1:].T
        dc = dc * f
    return [dw, db, h.T @ error, error.sum(keepdims=True)]


def experiment(values, seed):
    rng = np.random.default_rng(seed)
    mean, scale = values[:TRAIN].mean(), values[:TRAIN].std()
    z = (values - mean) / scale
    windows = np.lib.stride_tricks.sliding_window_view(z, WINDOW)[:-1]
    targets = z[WINDOW:]
    split = TRAIN - WINDOW
    weights = rng.normal(0, 1/np.sqrt(HIDDEN+1), (HIDDEN+1, 4*HIDDEN))
    bias = np.zeros(4*HIDDEN)
    bias[HIDDEN:2*HIDDEN] = 1
    params = [weights, bias, rng.normal(0, 1/np.sqrt(HIDDEN), HIDDEN), np.zeros(1)]
    first, second = ([np.zeros_like(p) for p in params] for _ in range(2))
    step = 0
    for _ in range(EPOCHS):
        order = rng.permutation(split)
        for start in range(0, split, BATCH):
            indices = order[start:start+BATCH]
            grads = gradients(windows[indices], targets[indices], params)
            step += 1
            for p, grad, m, v in zip(params, grads, first, second):
                m *= .9
                m += .1 * grad
                v *= .999
                v += .001 * grad**2
                p -= RATE * (m/(1-.9**step)) / (np.sqrt(v/(1-.999**step)) + 1e-8)
    preds = forward(windows[split:], params)[0] * scale + mean
    return preds
