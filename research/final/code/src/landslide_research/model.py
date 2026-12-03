"""Train-only preprocessing, validation selection, independent test, and inference."""
from copy import deepcopy
from pathlib import Path
import json
import platform

import joblib
import numpy as np
import pandas as pd
import sklearn
import scipy
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, roc_auc_score, confusion_matrix,
                             precision_score, recall_score, f1_score, precision_recall_curve)
from sklearn.neural_network import MLPClassifier

from .data import check_splits, GROUPS, frame_hash
from .schema import FEATURES, NUMERIC, CATEGORICAL, CATEGORIES, SCHEMA_VERSION, make_preprocessor


def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def _features(frame):
    missing = set(FEATURES) - set(frame)
    if missing:
        raise ValueError(f'Missing GIS features: {sorted(missing)}')
    result = frame[FEATURES].apply(pd.to_numeric, errors='coerce')
    return result.replace([np.inf, -np.inf], np.nan)


def _status(frame, observed, max_missing):
    x = _features(frame)
    status = pd.Series('ok', index=frame.index, dtype=object)
    missing = x[NUMERIC].isna().sum(axis=1)
    status.loc[missing > max_missing] = 'insufficient_numeric'
    for key in CATEGORICAL:
        status.loc[~x[key].isin(observed[key])] = 'unseen_category'
        status.loc[~x[key].isin(CATEGORIES[key])] = 'invalid_category'
        status.loc[x[key].isna()] = 'missing_categorical'
    if 'gis_status' in frame:
        bad = ~frame.gis_status.isin(['ok', 'partial_numeric'])
        status.loc[bad] = frame.loc[bad, 'gis_status'].fillna('missing_gis_status')
    return x, status


def _labels(frame):
    if 'label' not in frame:
        raise ValueError('Missing label.')
    labels = pd.to_numeric(frame.label, errors='coerce')
    if not labels.isin([0, 1]).all() or labels.nunique() != 2:
        raise ValueError('Each training/evaluation subset must contain both binary labels 0 and 1.')
    return labels.astype(int).to_numpy()


def metrics(y, scores, threshold):
    y = np.asarray(y, dtype=int)
    prediction = np.asarray(scores) >= threshold
    both = len(np.unique(y)) == 2
    return dict(n=int(len(y)), positive_fraction=float(np.mean(y)),
                average_precision=float(average_precision_score(y, scores)) if both else None,
                roc_auc=float(roc_auc_score(y, scores)) if both else None,
                precision=float(precision_score(y, prediction, zero_division=0)),
                recall=float(recall_score(y, prediction, zero_division=0)),
                f1=float(f1_score(y, prediction, zero_division=0)),
                confusion_matrix=confusion_matrix(y, prediction, labels=[0, 1]).tolist())


def _threshold(y, scores):
    precision, recall, thresholds = precision_recall_curve(y, scores)
    denominator = precision[:-1] + recall[:-1]
    f1 = np.divide(2 * precision[:-1] * recall[:-1], denominator,
                   out=np.zeros_like(denominator), where=denominator != 0)
    # Deterministic tie: largest threshold among equal best validation F1 values.
    return float(thresholds[np.flatnonzero(np.isclose(f1, f1.max()))[-1]])


def train(frame, output, seed=42, epochs=150, trees=200, patience=15, max_missing=2, provenance=None):
    check_splits(frame)
    if epochs < 1 or trees < 1 or patience < 1 or not 0 <= max_missing < len(NUMERIC):
        raise ValueError('Invalid training limits.')
    # Test labels/features are not inspected, transformed or used for model selection.
    train_rows = frame.loc[frame.split == 'train'].copy()
    valid_rows = frame.loc[frame.split == 'valid'].copy()
    y_train, y_valid_all = _labels(train_rows), _labels(valid_rows)
    x = _features(train_rows)
    observed = {key: sorted(x[key].dropna().unique().tolist()) for key in CATEGORICAL}
    for name in NUMERIC:
        if x[name].isna().all():
            raise ValueError(f'Entire train feature is missing: {name}')
    _, train_status = _status(train_rows, observed, max_missing)
    if not train_status.eq('ok').all():
        raise ValueError(f'Invalid train rows: {train_status.value_counts().to_dict()}; review, do not silently drop.')
    learned_max_missing = int(x[NUMERIC].isna().sum(axis=1).max())
    x_valid, status_valid = _status(valid_rows, observed, learned_max_missing)
    eligible = status_valid.eq('ok').to_numpy()
    if not eligible.any() or len(np.unique(y_valid_all[eligible])) != 2:
        raise ValueError('Supported validation rows need both classes; inspect category/missing-data coverage.')
    y_valid = y_valid_all[eligible]
    prep = make_preprocessor()
    xt = prep.fit_transform(x)
    xv = prep.transform(x_valid.loc[status_valid.eq('ok')])
    models = {
        'dummy': DummyClassifier(strategy='prior'),
        'lr': LogisticRegression(C=1, max_iter=2000, random_state=seed),
        'rf': RandomForestClassifier(n_estimators=trees, max_depth=10, min_samples_leaf=3,
                                     random_state=seed, n_jobs=1),
        'gbdt': HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, l2_regularization=1,
                                               early_stopping=False, random_state=seed),
    }
    report = {}
    thresholds = {}
    for name, estimator in models.items():
        estimator.fit(xt, y_train)
        scores = estimator.predict_proba(xv)[:, 1]
        thresholds[name] = _threshold(y_valid, scores)
        report[name] = metrics(y_valid, scores, thresholds[name])
    mlp = MLPClassifier(hidden_layer_sizes=(32, 16), solver='adam', alpha=.01,
                        batch_size=min(32, len(xt)), learning_rate_init=.001,
                        early_stopping=False, random_state=seed)
    best_ap, best_epoch, stale, best_mlp = -1., 0, 0, None
    for epoch in range(1, epochs + 1):
        mlp.partial_fit(xt, y_train, classes=np.array([0, 1]))
        ap = average_precision_score(y_valid, mlp.predict_proba(xv)[:, 1])
        if ap > best_ap + 1e-8:
            best_ap, best_epoch, stale, best_mlp = float(ap), epoch, 0, deepcopy(mlp)
        else:
            stale += 1
        if stale >= patience:
            break
    models['mlp'] = best_mlp
    scores = best_mlp.predict_proba(xv)[:, 1]
    thresholds['mlp'] = _threshold(y_valid, scores)
    report['mlp'] = metrics(y_valid, scores, thresholds['mlp'])
    # In insertion order, a tie keeps the simpler baseline rather than a larger model.
    selected = max(models, key=lambda name: report[name]['average_precision'])
    used = pd.concat([train_rows, valid_rows])
    guard = {column: sorted(set(used[column].dropna().astype(str).str.strip()) - {''})
             for column in ['record_id', *GROUPS] if column in used}
    base = dict(schema_version=SCHEMA_VERSION, preprocessor=prep, observed_categories=observed,
                max_missing_numeric=learned_max_missing, feature_names=prep.get_feature_names_out().tolist(),
                input_features=FEATURES, seed=seed, development_hash=frame_hash(used), development_groups=guard,
                heldout_hash=frame_hash(frame.loc[frame.split == 'test']),
                versions=dict(python=platform.python_version(), sklearn=sklearn.__version__, numpy=np.__version__,
                              pandas=pd.__version__, scipy=scipy.__version__, joblib=joblib.__version__),
                provenance=provenance or {}, training_counts=dict(train=len(train_rows), valid=len(valid_rows)),
                scope='static susceptibility; pseudo-absence labels; no rainfall; not calibrated occurrence probability')
    target = Path(output)
    target.mkdir(parents=True, exist_ok=False)
    (target / 'candidates').mkdir()
    for name, estimator in models.items():
        bundle = {**base, 'model': estimator, 'model_name': name, 'threshold': thresholds[name]}
        joblib.dump(bundle, target / 'candidates' / f'{name}.joblib')
        if name == selected:
            joblib.dump(bundle, target / 'model.joblib')
    summary = dict(selected_model=selected, threshold=thresholds[selected], validation=report,
                   selection_metric='validation average_precision', threshold_rule='maximum validation F1',
                   validation_coverage=dict(total=len(valid_rows), supported=int(eligible.sum()),
                                            statuses=status_valid.value_counts().to_dict()),
                   mlp_best_epoch=best_epoch, mlp_last_epoch=epoch,
                   seed=seed, development_hash=base['development_hash'], versions=base['versions'],
                   scope=base['scope'])
    write_json(target / 'validation.json', summary)
    write_json(target / 'feature_schema.json', {key: value for key, value in base.items()
                                               if key not in ['preprocessor', 'development_groups']})
    (target / 'MODEL_CARD.md').write_text(
        f'# Model nhạy cảm sạt lở tĩnh\n\nModel: {selected}; threshold: {thresholds[selected]:.6f}.\n\n'
        'Chọn bằng validation average precision; ngưỡng tối đa F1 trên validation. Test chưa được đánh giá. '
        'MLP dùng validation bên ngoài để dừng sớm. Không fit lại trên valid/test.\n\n'
        'Đầu vào: 10 biến liên tục (giá trị lưu trong raster) và 2 danh mục one-hot, 37 thành phần. '
        'Thiếu vượt mức từng gặp trong train, mã danh mục chưa học hoặc ngoài AOI: không trả điểm.\n\n'
        'Nhãn 0 là mẫu đối chứng giả định. Điểm không phải xác suất xảy ra sạt lở theo thời gian. '
        'Chưa có mưa. Tính tin cậy phụ thuộc tọa độ, chất lượng inventory và tập kiểm tra không gian.\n', encoding='utf-8')
    return summary


def load_bundle(path):
    # Joblib uses pickle: load only artifacts you produced or otherwise trust.
    bundle = joblib.load(path)
    if bundle.get('schema_version') != SCHEMA_VERSION or bundle.get('input_features') != FEATURES:
        raise ValueError('Incompatible model schema.')
    if bundle['versions']['sklearn'] != sklearn.__version__:
        raise ValueError('Use the recorded scikit-learn version to load this model.')
    return bundle


def predict(bundle, frame):
    x, status = _status(frame, bundle['observed_categories'], bundle['max_missing_numeric'])
    out = frame.copy()
    out['prediction_status'] = status
    out['score'] = np.nan
    out['predicted_label'] = pd.Series(pd.NA, index=frame.index, dtype='Int64')
    supported = status.eq('ok')
    if supported.any():
        transformed = bundle['preprocessor'].transform(x.loc[supported])
        scores = bundle['model'].predict_proba(transformed)[:, 1]
        out.loc[supported, 'score'] = scores
        out.loc[supported, 'predicted_label'] = (scores >= bundle['threshold']).astype(int)
    return out


def evaluate(bundle, frame):
    if 'split' not in frame or not frame.split.eq('test').all():
        raise ValueError('Evaluation accepts held-out test rows only.')
    check_splits(frame, require_all=False)
    y = _labels(frame)
    for column, known in bundle['development_groups'].items():
        if column not in frame:
            if column in ['site_id', 'event_id']:
                raise ValueError(f'Missing evaluation group metadata: {column}')
            continue
        current = set(frame[column].dropna().astype(str).str.strip()) - {''}
        if current.intersection(known):
            raise ValueError(f'Test/development overlap (leakage): {column}')
    if frame_hash(frame) != bundle['heldout_hash']:
        raise ValueError('Test checksum differs from frozen held-out rows; do not change or subset test after selection.')
    prediction = predict(bundle, frame)
    supported = prediction.prediction_status.eq('ok').to_numpy()
    report = dict(model=bundle['model_name'], threshold=bundle['threshold'], n_total=len(frame),
                  n_scored=int(supported.sum()), coverage=float(supported.mean()),
                  status_counts=prediction.prediction_status.value_counts().to_dict(),
                  total_positive_fraction=float(y.mean()), test_hash=frame_hash(frame),
                  metrics=metrics(y[supported], prediction.loc[supported, 'score'], bundle['threshold']) if supported.any() else None,
                  scope=bundle['scope'], metrics_scope='supported test subset; report coverage with every metric')
    province_column = 'gis_province' if 'gis_province' in frame else 'province'
    if province_column in frame:
        report['by_province'] = {}
        province_values = frame[province_column].fillna('unknown')
        for province in province_values.unique():
            mask = province_values.eq(province).to_numpy() & supported
            report['by_province'][str(province)] = dict(n_total=int(province_values.eq(province).sum()),
                n_scored=int(mask.sum()), metrics=metrics(y[mask], prediction.loc[mask, 'score'], bundle['threshold']) if mask.any() else None)
    return report, prediction
