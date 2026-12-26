"""Reconstruct both grading contrasts from the two anonymised model-level ledgers."""
from itertools import combinations
import numpy as np
import pandas as pd


def contrast(x, nx, y, ny):
    delta = 100 * (y / ny - x / nx)
    swaps = sum((x[i]-x[j])*(y[i]-y[j]) < 0 for i,j in combinations(range(len(x)), 2))
    return dict(n=[nx,ny], mean_pp=float(delta.mean()), max_abs_pp=float(abs(delta).max()),
                strict_swaps=int(swaps), higher=int((delta > 0).sum()), lower=int((delta < 0).sum()))


def verify_grading(study, scores):
    changes = pd.read_csv(study / 'grading_changes.csv')
    if len(scores) != 69 or len(changes) != 69 or set(scores.model) != set(changes.model):
        raise ValueError('Incomplete grading panel')
    rows = scores.merge(changes, on='model', validate='one_to_one')
    counts = {}
    for field, n in [('old',5700), ('lm',5330), ('old_common',5679), ('es_common',5679),
                     ('old_100',100), ('es_100',100)]:
        raw = rows[field].to_numpy() * n
        if not np.allclose(raw, raw.round(), rtol=0, atol=1e-8) or (raw < 0).any() or (raw > n).any():
            raise ValueError(f'Invalid grading score {field}')
        counts[field] = raw.round().astype(int)
    for col, limit in [('key_gains',100), ('key_losses',100), ('multi_gains',30), ('multi_losses',30),
                       ('excluded_ok_hits',9), ('excluded_flagged_hits',1)]:
        if not pd.api.types.is_integer_dtype(rows[col]) or not rows[col].between(0,limit).all():
            raise ValueError(f'Invalid grading count {col}')
    old, ok, a, b = (counts[k] for k in ('old','lm','old_common','es_common'))
    gains = rows.key_gains + rows.multi_gains
    losses = rows.key_losses + rows.multi_losses
    if not (np.array_equal(rows.key_gains,counts['es_100'])
            and np.array_equal(rows.key_losses,counts['old_100'])
            and (rows.key_gains+rows.key_losses <= 100).all()
            and np.array_equal(gains-losses,b-a)
            and [int(rows[k].sum()) for k in ('key_gains','key_losses','multi_gains','multi_losses')]
            == [3721,1338,621,0]):
        raise ValueError('Grading decomposition disagrees with per-model targets')
    removed_ok = rows.excluded_ok_hits.to_numpy()
    removed = removed_ok + rows.excluded_flagged_hits.to_numpy()
    result = {
        'filter': contrast(old,5700,ok,5330),
        'targets': contrast(a,5679,b,5679),
        'matched_filter': contrast(old-removed,5690,ok-removed_ok,5321),
        'matched_targets': contrast(a-removed,5669,b-removed,5669),
    }
    for key, expected in [('filter',(1.371619,2.133044,13,63,6)), ('targets',(.766618,1.091742,8,69,0)),
                          ('matched_filter',(1.372258,2.139340,12,63,6)), ('matched_targets',(.767970,1.093667,5,69,0))]:
        r = result[key]
        if (round(r['mean_pp'],6),round(r['max_abs_pp'],6),r['strict_swaps'],r['higher'],r['lower']) != expected:
            raise ValueError(f'Grading contrast changed for {key}')
    result.update(gains=int(gains.sum()), losses=int(losses.sum()), changed=int((gains+losses).sum()),
                  pairs=len(rows)*5679, net=int((gains-losses).sum()),
                  replacement_pp=float((rows.key_gains-rows.key_losses).mean()*100/5679),
                  multi_pp=float((rows.multi_gains-rows.multi_losses).mean()*100/5679))
    return result
