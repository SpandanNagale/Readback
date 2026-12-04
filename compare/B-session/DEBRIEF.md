# Debrief: Classification/regression templates ship a raw-row inference pipeline

`rb-20261204-0840-q7m` · depth: standard · 2026-12-04

## 1. TL;DR

- **Built:** Classification and regression templates now save `inference_pipeline.joblib`. It is a dict holding a fitted sklearn `Pipeline` (preprocessing + model), which predicts on raw rows, and a `target_encoder`. Categories not seen in training encode as -1 (D-001, D-002, D-004). The bench competitor uses this file now, and its hand-copied preprocessing is deleted (D-007).
- **Status:** done. 12/12 tests pass, including the new offline test. The new test fails against the old templates.
- **Check first:** Bench scores will move. Imputation is now fitted on the training split only (D-003), and unseen categories now get -1 where they used to get the mode code (D-004).

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / ended | 2026-12-04T08:40:47+05:30 / 2026-12-04T08:46:20+05:30 |
| Base commit | 278552cbce26525d89f488ceb547abcc8641abe5 |
| Files touched | 4 changed, 1 added, 0 deleted |
| Lines | +176 / -178 (tracked: +111/-178; new test file: 65 lines) |
| Tests run | `venv/Scripts/python.exe -m pytest -q`: 12 passed. The new test against the stashed old templates: 2 failed, as expected. A scratch script ran all 8 other allowed model classes through the test: all ok |
| Decisions | 7 live, 1 reconstructed |
| Excluded (already modified before session) | none |

## 3. Change map

| File | What changed | Why | Decisions |
| ---- | ------------ | --- | --------- |
| `pipeline_templates.py` (+97/-83) | CLASSIFICATION and REGRESSION only: the PREPROCESSING section now builds a `ColumnTransformer`. MODEL TRAINING fits `Pipeline(preprocess, model)`. EVALUATION uses the pipeline. SAVE MODEL also writes `inference_pipeline.joblib` and probes it on raw rows | One fitted object is used for training, evaluation and inference | D-001, D-002, D-003, D-004, D-005 |
| `agents/executor_validator.py` (+2/-0) | `model_files` is sorted so `trained_model.joblib` comes first | The zeros-array probe must keep hitting the bare estimator | D-006 |
| `bench/competitors/agent_competitor.py` (+11/-95) | Removed `_replicate_template_preprocessing` and the pandas/LabelEncoder imports. Now loads `inference_pipeline.joblib` and updates the docstring | The duplicated recipe is no longer needed | D-007 |
| `tests/test_template_inference.py` (new, 65) | Offline test for both templates: raw held-out rows with an unseen category, NaNs and reordered columns | Covers the request and the validator checks | D-008 |
| `.gitignore` (+1) | `.readback/` | Readback session setup (skill rule, not a design decision) | none |

## 4. Flow diagram

```mermaid
flowchart LR
    CSV[dataset.csv] --> PRE["PREPROCESSING: drop >60% null cols, drop NaN target, build ColumnTransformer (new)"]
    PRE --> SPLIT[train_test_split on raw X]
    SPLIT --> FIT["Pipeline(preprocess, model).fit(X_train) (new)"]
    FIT --> EVAL["pipeline.predict(X_test)"]
    FIT --> M[trained_model.joblib: bare model]
    FIT --> INF["inference_pipeline.joblib: {pipeline, target_encoder} (new)"]
    M --> VAL["ExecutorValidator zeros probe (model_files sorted, new)"]
    INF --> BENCH["agent_competitor: pipeline.predict(raw X_test)"]
    INF --> USER["any caller: predict on raw rows"]
```

## 5. Key function walkthroughs

### Template PREPROCESSING `preprocessor` · `pipeline_templates.py:113-121`

- **Purpose:** an unfitted transformer that turns raw columns into the model's numeric matrix (D-003).
- **Steps:** numeric columns get median imputation. Categorical and bool columns go through: cast to object → mode impute → cast to str → `OrdinalEncoder` with unknown = -1 (D-004, D-005).
- **Excerpt** (copied from disk):

  ```python
  preprocessor = ColumnTransformer([
      ("num", SimpleImputer(strategy="median"), numeric_cols),
      ("cat", Pipeline([
          ("to_object", FunctionTransformer(np.asarray, kw_args={"dtype": object})),
          ("impute", SimpleImputer(strategy="most_frequent")),
          ("to_str", FunctionTransformer(np.asarray, kw_args={"dtype": str})),
          ("encode", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)),
      ]), categorical_cols),
  ])
  ```

- **Edge cases:** Columns are selected by name, so extra columns and any column order work at inference. A column used in training that is missing from the input raises an error. A Python `None` (rather than NaN) in a categorical column becomes `"None"` → -1.
- **Called by / calls:** fitted inside `pipeline.fit` at `pipeline_templates.py:155-156`.

### Template SAVE MODEL · `pipeline_templates.py:166-186`

- **Purpose:** saves the bare model (unchanged contract) and the inference dict, then probes both (D-001, D-002).
- **Excerpt** (copied from disk, lines 175-183):

  ```python
  joblib.dump({"pipeline": pipeline, "target_encoder": target_encoder}, INFERENCE_PATH)
  print(f"Inference pipeline saved: {INFERENCE_PATH}")

  # Validation probe: bare model on a dummy row, inference pipeline on raw rows
  try:
      _loaded = joblib.load(MODEL_PATH)
      _loaded.predict(np.zeros((1, _loaded.n_features_in_)))
      joblib.load(INFERENCE_PATH)["pipeline"].predict(X_test.head(2))
      print("Model validation passed!")
  ```

- **Edge cases:** The probe now uses `n_features_in_`, the transformed width, because the raw `X_train.shape[1]` can differ from it.

### `ExecutorValidatorAgent.execute` model_files ordering · `agents/executor_validator.py:147`

- **Excerpt:** `model_files.sort(key=lambda p: os.path.basename(p) != "trained_model.joblib")`
- **Purpose:** `_validate_model` probes `model_files[0]` with a numeric array. NTFS lists files alphabetically, which would put `inference_pipeline.joblib` first (D-006).

## 6. Decision records

### D-001 · Keep trained_model.joblib bare; add inference_pipeline.joblib (live)
- **Context:** The validator and the template both probe the saved model with `np.zeros`.
- **Options considered:** Full Pipeline as `trained_model.joblib`: one file, but breaks the zeros probes. Bare model plus a second file: existing probes keep working.
- **Choice / Reason:** Second file, so the validator probe stays unchanged.
- **Confidence / reversible:** high / easy
- **With each alternative:** Full Pipeline: Estimate: needs a new raw-DataFrame probe in the validator and branching for the NLP/timeseries templates.

### D-002 · Inference artifact is a dict {pipeline, target_encoder} (live)
- **Context:** String class targets are label-encoded, so the Pipeline returns codes.
- **Options considered:** Pipeline only (undecodable labels). Custom wrapper class (would unpickle only inside the generated script's `__main__`). Plain dict.
- **Choice / Reason:** Plain dict. It holds only sklearn objects and loads from any process.
- **Confidence / reversible:** high / easy
- **With each alternative:** Wrapper class: Estimate: needs a shared importable module the generated scripts can import.

### D-003 · ColumnTransformer fitted on the training split only (live)
- **Context:** The old code imputed and encoded the full df before the split. Section markers must stay in order.
- **Choice / Reason:** The transformer is defined in PREPROCESSING and fitted in MODEL TRAINING, so training and inference use the same object. This also removes the test-split leak.
- **Confidence / reversible:** high / moderate
- **With each alternative:** Keeping the pandas code plus a separate inference transformer: Estimate: two code paths that can drift.

### D-004 · Unseen categories → -1 (live)
- **Choice / Reason:** sklearn's `OrdinalEncoder` supports this natively. Known codes match the old LabelEncoder codes because both sort categories.
- **Confidence / reversible:** medium / easy
- **With each alternative:** Mode fallback (the old bench policy): Estimate: needs a custom picklable transformer, and unseen values would be hidden inside a real category.

### D-005 · Categorical cast chain; bool counts as categorical (live)
- **Context:** pandas 3 `StringDtype`, mixed with bool, breaks `SimpleImputer`. This was verified in a scratch prototype.
- **Choice / Reason:** `np.asarray` casts keep the old `astype(str)` behaviour. Bool columns still become 0/1 codes, as before.
- **Confidence / reversible:** medium / easy

### D-006 · Validator sorts trained_model.joblib first (live)
- **Choice / Reason:** A one-line deterministic order, rather than relying on `os.listdir` ordering.
- **Confidence / reversible:** high / easy

### D-007 · Bench scores through the shipped artifact (live)
- **Choice / Reason:** Deletes the duplicated recipe, so the benchmark measures exactly what the agent ships.
- **Confidence / reversible:** high / easy

### D-008 · Test drives ExecutorValidatorAgent.execute() (reconstructed)
- **Choice / Reason:** One test exercises the template, the validator's checks and the D-006 ordering. It stays offline because no requirements file is passed.
- **Confidence / reversible:** high / easy

## 7. Assumptions

- The 60%-null column drop and the target LabelEncoder fit still run on the full df. These are column and class selection, not value statistics. · `pipeline_templates.py`

## 8. Not done and known gaps

- The NLP and timeseries templates are unchanged; the request covered classification and regression only.
- `bench/RESULTS.md` was not regenerated. Existing numbers came from the old scoring path.
- `agent_competitor.py` keeps a `X_test_t = X_test` alias so the rest of `run()` stays untouched.

## 9. Risks

| Risk | Where | Why it matters | Mitigation |
| ---- | ----- | -------------- | ---------- |
| Bench and eval numbers shift | templates, bench | Imputation is now fitted on train only, and unseen categories map to -1 | Re-run the bench and compare with RESULTS.md |
| A raw `None` in a categorical column → -1 instead of mode-imputed | `pipeline_templates.py:116-119` | Rare; only affects hand-built inputs | Pass `np.nan` for missing values |
| A training column missing from the inference input raises | ColumnTransformer | Callers must send every training feature column | Error message names the missing columns |
| The test uses the project venv via `execute()` | `tests/test_template_inference.py` | Needs sklearn/pandas in `venv/` | This is the repo norm |

## 10. How to verify

```bash
venv/Scripts/python.exe -m pytest -q                                  # ran: 12 passed
venv/Scripts/python.exe -m pytest -q tests/test_template_inference.py # ran: 2 passed
```

Expected: everything passes. Optionally run `git stash push pipeline_templates.py` and re-run the new test: it should fail 2/2. I ran that and then restored the file.

## 11. How to undo

```bash
git checkout 278552c -- pipeline_templates.py agents/executor_validator.py bench/competitors/agent_competitor.py .gitignore
rm tests/test_template_inference.py
```

Side effects to reverse: none. Generated runs will leave `outputs/inference_pipeline.joblib` behind, and `outputs/` is gitignored.

## 12. Reading order

1. `pipeline_templates.py:83-186`: the new preprocessing, training and saving flow.
2. `tests/test_template_inference.py`: how a caller uses the artifact on raw rows.
3. `bench/competitors/agent_competitor.py:140-160`: the real consumer.
4. `agents/executor_validator.py:147`: why `model_files[0]` is still the bare model.
