"""Pre-drive expectation models. Usage: DERIVED_DIR
Chronological design: fit 2023-24 -> choose on 2025 -> refit 2023-25 -> score 2026 once (never used for fitting or choosing).
Only information known at the first snap is used. The offense's own quality is deliberately NOT a feature, so the
expectation means "an average FBS offense in this spot against this defense".
"""
import sys, json, numpy as np, pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.compose import make_column_transformer
from sklearn.preprocessing import SplineTransformer, StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import HistGradientBoostingClassifier as HC, HistGradientBoostingRegressor as HR
from sklearn.metrics import log_loss, brier_score_loss, mean_absolute_error, mean_squared_error
D = sys.argv[1]
d = pd.read_parquet(f'{D}/drives_rated.parquet')
d = d[d.season >= 2023].copy()
d['score'] = (d.points > 0).astype(int)
d['hs'] = d.half_sec.clip(0, 1800); d['late'] = d.half_sec.clip(0, 240); d['gs'] = d.game_sec.clip(0, 3600)
d['m'] = d.margin.clip(-28, 28); d['h2'] = (d.per >= 3).astype(int)
d['late_trail'] = np.where(d.h2.eq(1), (900 - d.game_sec.clip(0, 900)) / 900 * d.m, 0)
d['home'] = np.where(d.neutral.astype(str) == 'True', 0, np.where(d.is_home, 1, -1))
FP = ['start_yte']
NUM = ['start_yte', 'late', 'm']; LIN = ['def_rate', 'home', 'h2', 'late_trail']; CAT = ['start_type']
ALL = NUM + LIN + CAT
prep = lambda: make_column_transformer((make_pipeline(SplineTransformer(n_knots=6, degree=3), StandardScaler()), NUM),
                                       (StandardScaler(), LIN), (OneHotEncoder(handle_unknown='ignore'), CAT))
fponly = lambda: make_column_transformer((make_pipeline(SplineTransformer(n_knots=6, degree=3), StandardScaler()), FP))
num = lambda x: x[NUM + LIN].assign(st=x.start_type.map({'kickoff': 0, 'punt': 1, 'turnover': 2, 'other': 3}), hs=x.hs, gs=x.gs)
hkw = dict(learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=150, l2_regularization=5., random_state=0)

def fit_predict(tr, te):
    """returns {model: (p_score, exp_points)}"""
    o = {'Season average': (np.full(len(te), tr.score.mean()), np.full(len(te), tr.points.mean()))}
    a = make_pipeline(fponly(), LogisticRegression(C=1., max_iter=2000)).fit(tr, tr.score)
    b = make_pipeline(fponly(), Ridge(10.)).fit(tr, tr.points)
    o['Field position only'] = (a.predict_proba(te)[:, 1], b.predict(te))
    a = make_pipeline(prep(), LogisticRegression(C=.3, max_iter=3000)).fit(tr, tr.score)
    b = make_pipeline(prep(), Ridge(30.)).fit(tr, tr.points)
    o['Regularized regression'] = (a.predict_proba(te)[:, 1], b.predict(te))
    a = HC(max_iter=160, **hkw).fit(num(tr), tr.score); b = HR(max_iter=160, **hkw).fit(num(tr), tr.points)
    o['Gradient boosting'] = (a.predict_proba(num(te))[:, 1], b.predict(num(te)))
    return {k: (np.clip(p, .001, .999), np.clip(e, 0, 7)) for k, (p, e) in o.items()}

def table(te, P):
    return pd.DataFrame({k: dict(log_loss=log_loss(te.score, p), brier=brier_score_loss(te.score, p), mae=mean_absolute_error(te.points, e),
                                 rmse=mean_squared_error(te.points, e) ** .5, mean_pred=e.mean(), mean_act=te.points.mean()) for k, (p, e) in P.items()}).T

tr, va = d[d.season <= 2024], d[d.season == 2025]
V = table(va, fit_predict(tr, va)); print('VALIDATION 2025\n', V.round(4))
best = V.drop(index=['Season average', 'Field position only']).log_loss.idxmin()
best_pts = V.drop(index=['Season average', 'Field position only']).rmse.idxmin()
tr, te = d[d.season <= 2025], d[d.season == 2026].copy()
P = fit_predict(tr, te); notgt = (te.off != '59').values
sub = {k: (p[notgt], e[notgt]) for k, (p, e) in P.items()}
T = table(te[notgt], sub); print('TEST 2026 (FBS excluding GT)\n', T.round(4)); print('chosen', best, best_pts)
print('GT only\n', table(te[~notgt], {k: (p[~notgt], e[~notgt]) for k, (p, e) in P.items()}).round(4))
te['p_score'] = P[best][0]; te['xp'] = P[best_pts][1]
# paired game bootstrap: is the improvement over field position alone real?
x = te[notgt]; rng = np.random.default_rng(1)
ll = lambda p: -(x.score * np.log(p) + (1 - x.score) * np.log(1 - p))
dif = pd.Series((ll(sub['Field position only'][0]) - ll(sub[best][0])).values, index=x.index).groupby(x.game).agg(['sum', 'size']).values
bs = [(lambda q: q[:, 0].sum() / q[:, 1].sum())(dif[rng.integers(0, len(dif), len(dif))]) for _ in range(2000)]
gain = [float(dif[:, 0].sum() / dif[:, 1].sum()), *map(float, np.percentile(bs, [2.5, 97.5]))]; print('log-loss gain vs field position', gain)
# calibration, 10 equal-count bins, game-bootstrap interval
q = pd.qcut(x.p_score, 10, labels=False, duplicates='drop'); cal = []
for b in range(int(q.max()) + 1):
    y = x[q == b]; g = y.groupby('game').score.agg(['sum', 'size']).values
    s = [(lambda z: z[:, 0].sum() / z[:, 1].sum())(g[rng.integers(0, len(g), len(g))]) for _ in range(500)]
    cal.append(dict(pred=float(y.p_score.mean()), act=float(y.score.mean()), lo=float(np.percentile(s, 2.5)), hi=float(np.percentile(s, 97.5)), n=len(y)))
print(pd.DataFrame(cal).round(3))
te.to_parquet(f'{D}/pred_2026.parquet')
json.dump(dict(valid=V.reset_index().to_dict('records'), test=T.reset_index().to_dict('records'), chosen=best, chosen_points=best_pts, gain=gain, calibration=cal,
               n_train=len(tr), n_valid=len(va), n_test=int(notgt.sum()), games_test=int(x.game.nunique()), bias=float((x.points - x.xp).mean())), open(f'{D}/models.json', 'w'), indent=1)
