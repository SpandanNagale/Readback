The classification and regression templates now save `trained_model.joblib` as a single sklearn `Pipeline` that runs the preprocessing and then the model, so it predicts on raw rows. All 13 tests pass: 10 existing plus 3 new. Nothing is committed.

To predict on new data:
```python
model = joblib.load("trained_model.joblib")
preds = model.predict(new_df[model.feature_names_in_])   # extra columns, including the target, are ignored
labels = model.label_classes_[preds]                     # only when the classification target was text
```

**What changed in `pipeline_templates.py`**
- **Raw-row handling:** missing numbers are filled with the median and missing categories with the most common value. A category not seen in training becomes `-1` instead of failing.
- **No more leakage:** these fill values and encodings are now learned from the training split only. Before, they were calculated on the full dataset before splitting.
- **Validator still passes:** the pipeline picks columns by position, so the executor validator's check, which sends rows of zeros, still works. I didn't change `agents/executor_validator.py`.
- **Text targets:** classification still converts a text target to numbers, and the class names are stored on the model as `label_classes_` so predictions can be turned back into labels.
- **Self-check:** the script's own check now predicts on a real held-out row instead of zeros. It still prints `Model validation passed!`.
- **Shared code:** the preprocessing and save-model code is written once and used by both templates. Section markers and the line the debugger looks for are unchanged; I confirmed the debugger still reads the five settings from a filled script.

**The new test** is `tests/test_template_inference.py` and runs without network access. It fills each template with a small CSV and runs the script. It then predicts on held-out rows that have missing values, an unseen category (`purple`), shuffled column order and the target column still attached. It also runs the validator's real model check. It covers RandomForest and XGBoost for classification and RandomForest for regression.

**Bench:** `bench/competitors/agent_competitor.py` no longer copies the preprocessing by hand (about 70 lines removed). It now loads the saved model and predicts on `X_test` directly.

**README:** I replaced the bench limitation about "no reusable inference path". The new text warns that older bench results aren't directly comparable with new ones, because the preprocessing changed.

The NLP and time-series templates are untouched, as you asked, and still save only the bare model.