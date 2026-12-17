"""Deep Knowledge Tracing (Piech et al., 2015): an LSTM over a student's answer history.

Input at step t is the pair (skill, correct) of the previous answer, as one index into an
embedding (2 per skill, plus a start token, so the first answer gets a prediction too). The
LSTM's output at step t gives P(correct) for every skill; the loss uses the skill actually
answered at t. Each prediction therefore sees only earlier answers.

Training uses windows of `window` answers; prediction runs over each student's whole history.
Hidden size and the number of epochs are chosen on validation students held out of the
training fold (`fit` holds out `val_frac` of them and keeps the epoch with the best AUC there).
"""

import numpy as np
import torch
from sklearn.metrics import roc_auc_score
from torch import nn


class Net(nn.Module):
    def __init__(self, n_skills, hidden, emb):
        super().__init__()
        self.n_skills = n_skills
        self.emb = nn.Embedding(2 * n_skills + 1, emb)  # last index is the start token
        self.lstm = nn.LSTM(emb, hidden, batch_first=True)
        self.drop = nn.Dropout(0.2)
        self.out = nn.Linear(hidden, n_skills)

    def forward(self, x, skills):
        h, _ = self.lstm(self.emb(x))
        logits = self.out(self.drop(h))
        return logits.gather(2, skills.unsqueeze(2)).squeeze(2)


def _encode(df, index, unknown):
    """Per student: (inputs, target skills, targets), all in time order."""
    out = []
    for _, g in df.groupby("user", sort=False):
        s = g["skill"].map(index).fillna(unknown).astype(int).to_numpy()
        c = g["correct"].to_numpy().astype(int)
        start = 2 * (unknown + 1)  # index of the start token
        x = np.concatenate([[start], s[:-1] * 2 + c[:-1]])
        out.append((x, s, c))
    return out


def _windows(seqs, window):
    for x, s, c in seqs:
        for i in range(0, len(s), window):
            yield x[i:i + window], s[i:i + window], c[i:i + window]


def _batch(items):
    t = max(len(s) for _, s, _ in items)
    X = np.zeros((len(items), t), dtype=np.int64)
    S = np.zeros((len(items), t), dtype=np.int64)
    Y = np.zeros((len(items), t), dtype=np.float32)
    M = np.zeros((len(items), t), dtype=bool)
    for i, (x, s, c) in enumerate(items):
        n = len(s)
        X[i, :n], S[i, :n], Y[i, :n], M[i, :n] = x, s, c, True
    return map(torch.from_numpy, (X, S, Y, M))


class DKT:
    def __init__(self, hidden=100, emb=64, epochs=20, batch=64, window=200, lr=1e-3,  # hidden: swept
                 val_frac=0.1, seed=0, threads=4):
        self.hidden, self.emb, self.epochs, self.batch = hidden, emb, epochs, batch
        self.window, self.lr, self.val_frac, self.seed, self.threads = window, lr, val_frac, seed, threads
        self.history = []

    def _predict_seqs(self, seqs):
        self.net.eval()
        preds = []
        with torch.no_grad():
            order = sorted(range(len(seqs)), key=lambda i: len(seqs[i][1]))
            out = [None] * len(seqs)
            for j in range(0, len(order), self.batch):
                idx = order[j:j + self.batch]
                X, S, _, M = _batch([seqs[i] for i in idx])
                p = torch.sigmoid(self.net(X, S)).numpy()
                for k, i in enumerate(idx):
                    out[i] = p[k, :len(seqs[i][1])]
            preds = out
        return preds

    def fit(self, train):
        torch.manual_seed(self.seed)
        torch.set_num_threads(self.threads)
        rng = np.random.default_rng(self.seed)
        skills = sorted(train["skill"].unique())
        self.index = {s: i for i, s in enumerate(skills)}
        self.unknown = len(skills)  # one extra skill slot for skills never seen in training
        users = np.array(sorted(train["user"].unique()))
        rng.shuffle(users)
        n_val = int(len(users) * self.val_frac)
        val_users = set(users[:n_val].tolist())
        val = train[train["user"].isin(val_users)]
        fit = train[~train["user"].isin(val_users)]
        seqs = _encode(fit, self.index, self.unknown)
        val_seqs = _encode(val, self.index, self.unknown)
        y_val = np.concatenate([c for _, _, c in val_seqs])

        self.net = Net(self.unknown + 1, self.hidden, self.emb)
        opt = torch.optim.Adam(self.net.parameters(), lr=self.lr)
        loss_fn = nn.BCEWithLogitsLoss(reduction="none")
        best, best_state = -1.0, None
        windows = list(_windows(seqs, self.window))
        for epoch in range(self.epochs):
            self.net.train()
            perm = rng.permutation(len(windows))
            total = 0.0
            for j in range(0, len(perm), self.batch):
                X, S, Y, M = _batch([windows[i] for i in perm[j:j + self.batch]])
                loss = (loss_fn(self.net(X, S), Y) * M).sum() / M.sum()
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
                opt.step()
                total += float(loss.detach()) * int(M.sum())
            auc = roc_auc_score(y_val, np.concatenate(self._predict_seqs(val_seqs)))
            self.history.append({"epoch": epoch + 1, "train_loss": total / sum(len(w[1]) for w in windows),
                                 "val_auc": float(auc)})
            if auc > best:
                best, best_state = auc, {k: v.clone() for k, v in self.net.state_dict().items()}
        self.net.load_state_dict(best_state)
        self.best_epoch = max(self.history, key=lambda h: h["val_auc"])["epoch"]
        return self

    def predict(self, test):
        seqs = _encode(test, self.index, self.unknown)
        preds = self._predict_seqs(seqs)
        # _encode walks students in the order they appear; test is sorted by user then time.
        return np.concatenate(preds)
