# Debrief: Raw-row inference artifact for the classification and regression templates

`rb-20261204-0920-p7m` · depth: standard · 2026-12-04

## 1. TL;DR

- **Built:** The classification and regression templates now save `inference_pipeline.joblib`, a dict holding `{"pipeline": preprocessing + model, "target_encoder": LabelEncoder or None}`. It predicts on raw rows, and category values unseen in training encode as -1 (D-001, D-003, D-004). Preprocessing is now one sklearn `ColumnTransformer` fit on the training split, so training and inference use the same fitted object (D-002). The validator always probes `trained_model.joblib` first (D-006). The bench now scores the saved bundle, and the hand-copied preprocessing is deleted (D-008). A new offline test covers all of this (D-007).
- **Status:** done: `pytest tests`: 12 passed. The new test fails against the old templates and also fails without the validator change.
- **Check first:** `pipeline_templates.py:99-185`: the new PREPROCESSING → SAVE MODEL flow. Imputation statistics now come from the 80% training split, so reported metrics can move slightly.

## 2. Session facts

| Fact | Value |
| ---- | ----- |
| Agent / model | claude-code / claude-opus-5-5 |
| Started / ended | 2026-12-04T09:20:19+05:30 / 2026-12-04T09:26:10+05:30 |
| Base commit | 278552cbce26525d89f488ceb547abcc8641abe5 |
| Files touched | 6 changed, 1 added, 0 deleted |
| Lines | +105 / -170 tracked (git diff --numstat), plus 73 lines in the new test file |
| Tests run | `venv/Scripts/python.exe -m pytest tests -q`: 12 passed. `pytest tests/test_template_inference.py`: 2 passed. With old `pipeline_templates.py` stashed: 2 failed. With old `executor_validator.py` stashed: failed on `model_predict_works` |
| Decisions | 8 live, 0 reconstructed |
| Excluded (already modified before session) | none |

## 3. Change map

| File | What changed | Why | Decisions |
| ---- | ------------ | --- | --------- |
| `pipeline_templates.py` | CLASSIFICATION + REGRESSION: new `INFERENCE_PATH`. Pandas imputation/LabelEncoder replaced by a `ColumnTransformer` fit on `X_train_raw`. Rows with a missing target are dropped. The bundle is dumped next to the model, and the validation probe also predicts on 5 raw rows. NLP/timeseries are untouched | One fitted object serves training and inference. The bundle loads anywhere because it holds only stock sklearn objects | D-001, D-002, D-003, D-004, D-005 |
| `agents/executor_validator.py` | `model_files` sorted so `trained_model.joblib` is first (+3 lines) | Without this, the zeros probe would hit the dict bundle on NTFS directory order | D-006 |
| `bench/competitors/agent_competitor.py` | `_replicate_template_preprocessing` deleted; the bundle is loaded and X_test is round-tripped through CSV and then predicted | The bench now scores the artifact the agent actually ships | D-008 |
| `tests/test_template_inference.py` | New: 2 parametrised cases (classification, regression) | Offline end-to-end check | D-007 |
| `README.md` | Benchmark limitation line now describes the bundle | Stale-doc fix; the old text said no inference path exists | D-008 |
| `bench/report.py` | Hint text "LabelEncoder" changed to "ordinal encoding" | Stale-doc fix | D-002 |
| `.gitignore` | `.readback/` added | Required by the readback skill setup | none (tooling) |

## 4. Flow diagram

```mermaid
flowchart LR
    CSV[dataset.csv] --> PRE[PREPROCESSING: drop >60% null cols, drop NaN-target rows, build ColumnTransformer NEW]
    PRE --> SPLIT[TRAIN TEST SPLIT: split raw, fit_transform train / transform test NEW]
    SPLIT --> FIT[model.fit on numeric arrays]
    FIT --> M[trained_model.joblib bare estimator]
    FIT --> B[inference_pipeline.joblib dict: Pipeline + target_encoder NEW]
    M --> V[ExecutorValidator zeros probe, model_files sorted NEW]
    B --> BENCH[bench agent_competitor: predict raw X_test NEW]
    B --> USER[any caller: predict raw rows]
```

## 5. Key function walkthroughs

### Template PREPROCESSING → SAVE MODEL · `pipeline_templates.py:99-185` (classification; regression is the same at 264-353, without the target encoder)

- **Signature:** module-level script sections, not a function
- **Purpose:** Build the preprocessing once, fit it on training rows, train the model, and save both the bare model and a raw-row inference bundle.
- **Inputs / outputs:** `df` from DATA LOADING → `trained_model.joblib` and `inference_pipeline.joblib` in the cwd.
- **Steps:**
  1. Drop rows whose target is missing (D-002).
  2. Treat every non-numeric feature as categorical (D-005).
  3. `ColumnTransformer`: median imputation for numeric columns; mode imputation then `OrdinalEncoder(-1 for unknown)` for categorical columns (D-004).
  4. Label-encode a non-numeric classification target and keep the encoder (D-003).
  5. Split the raw rows, then `fit_transform` on train and `transform` on test.
  6. Dump the model and the bundle. The probe checks both the zeros row and 5 raw rows.
- **Excerpt** (copied from disk, `pipeline_templates.py:109-125`):

  ```python
  # (d) Imputation + encoding as one fitted object, reused for raw-row inference.
  #     Numeric nulls -> median, categorical nulls -> mode, categories -> ordinal
  #     codes; categories unseen during training encode as -1.
  preprocessor = ColumnTransformer([
      ("num", SimpleImputer(strategy="median"), numeric_cols),
      ("cat", Pipeline([
          ("impute", SimpleImputer(strategy="most_frequent")),
          ("encode", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)),
      ]), categorical_cols),
  ])

  # (e) For classification: LabelEncoder on target column (decoded at inference)
  target_encoder = None
  if PROBLEM_TYPE == "classification":
      if not pd.api.types.is_numeric_dtype(df[TARGET_COLUMN]):
          target_encoder = LabelEncoder()
          df[TARGET_COLUMN] = target_encoder.fit_transform(df[TARGET_COLUMN].astype(str))
  ```

  `pipeline_templates.py:166-181`:

  ```python
  # === SECTION: SAVE MODEL ===
  print(f"Saving model to {MODEL_PATH} ...")
  joblib.dump(model, MODEL_PATH)
  print(f"Model saved: {MODEL_PATH}")
  joblib.dump({"pipeline": Pipeline([("preprocess", preprocessor), ("model", model)]),
               "target_encoder": target_encoder}, INFERENCE_PATH)
  print(f"Inference pipeline saved: {INFERENCE_PATH}")

  # Validation probe: load back and predict on dummy row, then on raw rows
  try:
      _loaded = joblib.load(MODEL_PATH)
      _n_features = X_train.shape[1]
      _dummy = np.zeros((1, _n_features))
      _loaded.predict(_dummy)
      _bundle = joblib.load(INFERENCE_PATH)
      _bundle["pipeline"].predict(X_test_raw.head(5))
  ```

- **Edge cases:** A raw frame with extra or reordered columns works: the ColumnTransformer selects by name (checked by hand under sklearn 1.8.0). Unseen categories map to -1, and NaN in raw rows is imputed (both covered by the test). An empty numeric or categorical list is allowed by ColumnTransformer.
- **Called by / calls:** Filled by `template_filler.fill_template`. Run by `ExecutorValidatorAgent.execute`. The section markers are unchanged, so `DebuggerAgent` section patching and `_is_template_pipeline` (MODEL_PATH line) still match.

### `ExecutorValidatorAgent.execute` model-file ordering · `agents/executor_validator.py:146-148`

- **Purpose:** Make `model_files[0]` always the bare estimator (D-006).
- **Excerpt** (copied from disk):

  ```python
          # The bare estimator goes first: it is what _validate_model and callers of
          # model_files[0] expect; inference_pipeline.joblib is a dict bundle with no predict().
          model_files.sort(key=lambda p: os.path.basename(p) != "trained_model.joblib")
  ```

- **Edge cases:** The sort is stable, so the remaining files keep listdir order. If `trained_model.joblib` is absent (e.g. after a debugger rewrite), the old behaviour applies.

### `run` bundle scoring · `bench/competitors/agent_competitor.py:146-156`

- **Purpose:** Score the agent's own artifact on held-out raw rows (D-008).
- **Excerpt** (copied from disk):

  ```python
      bundle_path = os.path.join(os.path.dirname(exec_result.model_files[0]), "inference_pipeline.joblib")
      try:
          bundle = joblib.load(bundle_path)
          model, target_encoder = bundle["pipeline"], bundle["target_encoder"]
      except Exception as e:
          raise BenchFailure("serialization", f"Could not load {bundle_path}: {e}") from e

      # CSV round-trip so dtypes match what the generated script inferred at training time.
      test_csv = work_dir / "agent_test_input.csv"
      X_test.to_csv(test_csv, index=False)
      X_test_t = pd.read_csv(test_csv, encoding="utf-8", on_bad_lines="skip")
  ```

- **Edge cases:** A run whose script the debugger rewrote without the bundle now fails as `serialization` instead of being scored. The downstream `_predict_proba_positive` works on a `Pipeline` because `Pipeline` exposes `predict_proba`/`decision_function` when its final step does.

## 6. Decision records

### D-001 · Keep trained_model.joblib as the bare estimator; add a separate inference_pipeline.joblib (live)

- **Context:** The validator probes `model_files[0]` with `np.zeros((1, n_features_in_))`. The debugger detects templates by the literal MODEL_PATH line, and the bench loads `model_files[0]`.
- **Options considered:**
  - Replace trained_model.joblib with a full sklearn Pipeline: one artifact, but a name-based ColumnTransformer cannot predict on a numeric zeros array.
  - Keep the bare model and save a second artifact: the validator and debugger contracts stay untouched, at the cost of two files.
- **Choice:** Keep the bare model and add a second artifact.
- **Reason:** The validator probe and debugger detection stay valid without changing their logic.
- **Confidence / reversible:** high / easy
- **With each alternative:**
  - Full Pipeline as trained_model.joblib: Estimate: `_validate_model` would report `model_predict_works=False` on every run unless the probe was rewritten to build a DataFrame from `feature_names_in_`.

### D-002 · Move template preprocessing into a sklearn ColumnTransformer fit on X_train (live)

- **Context:** The old PREPROCESSING section imputed and encoded the whole df in pandas with one reused LabelEncoder, so nothing fitted survived. The bench re-implemented that recipe by hand.
- **Options considered:**
  - Keep pandas preprocessing and additionally fit a parallel ColumnTransformer for inference: the smallest training-path change, but two copies of the recipe that can drift.
  - Replace imputation and encoding with a ColumnTransformer fit on X_train only: one source of truth. Imputation stats now come from the training rows only, so metrics can shift slightly.
- **Choice:** ColumnTransformer as the single preprocessing path.
- **Reason:** Training and inference cannot diverge when they use the same fitted object.
- **Confidence / reversible:** high / moderate
- **With each alternative:**
  - Parallel ColumnTransformer: Estimate: ~15 fewer changed lines in the training path, but every future recipe edit would need a matching edit. Unseen-category handling would differ between the evaluation metric and the inference path.

### D-003 · Inference artifact is a dict {"pipeline", "target_encoder"} of stock sklearn objects (live)

- **Context:** Classification targets are label-encoded because XGBClassifier needs 0..k-1. The generated script runs as `__main__`, so a custom class it defines would not unpickle in other code.
- **Options considered:**
  - Custom wrapper class with a decoding `predict()`: the nicest API, but it pickles as `__main__.X` and cannot be loaded elsewhere.
  - Stop encoding the target: the Pipeline returns labels directly, but XGBClassifier breaks on string labels.
  - Dict of a Pipeline plus the fitted target LabelEncoder: loads anywhere with sklearn, but the caller decodes the output.
- **Choice:** Dict bundle.
- **Reason:** Only stock sklearn objects get pickled, so the bundle loads in any process with sklearn installed.
- **Confidence / reversible:** medium / easy
- **With each alternative:**
  - Custom wrapper class: Estimate: `joblib.load` raises `AttributeError: Can't get attribute ... on <module '__main__'>` in the bench and in user code, unless the class moved into an importable module the generated script depends on.
  - No target encoding: Estimate: XGBClassifier runs with string targets would fail at fit and go through the debugger loop.

### D-004 · Unseen categories map to -1 via OrdinalEncoder(handle_unknown="use_encoded_value") (live)

- **Context:** Raw rows at inference may carry category values never seen in training.
- **Options considered:**
  - Map unseen values to the most frequent training code (the bench's old policy): the model sees what looks like a real category.
  - Map unseen values to -1: built into OrdinalEncoder and distinct from every seen code.
- **Choice:** -1 via OrdinalEncoder.
- **Reason:** It needs zero custom code and does not pretend an unseen value is the mode.
- **Confidence / reversible:** medium / easy
- **With each alternative:**
  - Mode fallback: Estimate: needs a custom transformer or a pre-step (≈10 lines) that cannot live in a stock-sklearn pickle. Predictions for unseen values would be biased toward the majority category.

### D-005 · Categorical columns = every non-numeric column (live)

- **Context:** The venv has pandas 3.0.2, which reads strings as `str` dtype. `include=['object']` only matches them through a deprecated compat path, and bool columns used to pass through unencoded.
- **Options considered:**
  - Keep `include=['object','category']`: deprecated under pandas 3, and the ColumnTransformer would silently drop bool and other columns.
  - `exclude=[np.number]` (implemented as "not in numeric_cols"): catches str, object, category and bool in one rule.
- **Choice:** Every non-numeric column is categorical.
- **Reason:** Every feature column lands in exactly one branch, so nothing is silently dropped.
- **Confidence / reversible:** high / easy
- **With each alternative:**
  - Keep object/category include: Estimate: bool features would vanish from the model. String columns would stop being selected when pandas removes the compat path.

### D-006 · Validator probes trained_model.joblib first, regardless of directory order (live)

- **Context:** The validator probes `model_files[0]` from `os.listdir`. `inference_pipeline.joblib` sorts before `trained_model.joblib`, and the dict bundle has no `predict()`.
- **Options considered:**
  - Name the bundle so it sorts after trained_model: no validator change, but it depends on listdir order.
  - Use a non-model extension for the bundle: hides a real artifact from `model_files`.
  - Sort `trained_model.joblib` first: one line, deterministic.
- **Choice:** Sort `trained_model.joblib` first.
- **Reason:** Deterministic on every filesystem, and the bundle stays visible in `model_files`.
- **Confidence / reversible:** high / easy
- **With each alternative:**
  - Name-based ordering: Estimate: works on NTFS, but fails intermittently on ext4, where listdir order is hash-based.
  - Non-model extension: Estimate: the bundle would be missing from `ExecutionResult.model_files` and the report's model list.

### D-007 · Test runs the filled script through ExecutorValidatorAgent.execute, then predicts held-out raw rows (live)

- **Context:** Need an offline test that fills a template, runs it, predicts raw held-out rows, and shows the validator still passes.
- **Options considered:**
  - `subprocess.run` the script and assert on the files: simpler, but skips the validator checks.
  - `ExecutorValidatorAgent().execute(...)`: runs the real validator offline, with no Ollama call.
- **Choice:** `ExecutorValidatorAgent.execute`.
- **Reason:** One run covers both the inference artifact and the validator contract.
- **Confidence / reversible:** high / easy
- **With each alternative:**
  - Plain subprocess: Estimate: about 2 lines shorter, but the D-006 regression would go undetected. Stashing the validator change does make the current test fail, which was verified.

### D-008 · Bench scores via inference_pipeline.joblib and deletes _replicate_template_preprocessing (live)

- **Context:** `agent_competitor.py` hand-copied the old preprocessing. After D-002 that copy is both redundant and wrong.
- **Options considered:**
  - Keep the replica and update it: two copies again.
  - Load the bundle and predict on raw X_test round-tripped through CSV: scores the shipped artifact.
- **Choice:** Load the bundle, with a CSV round-trip of X_test.
- **Reason:** The bench measures exactly what the agent ships.
- **Confidence / reversible:** medium / easy
- **With each alternative:**
  - Updated replica: Estimate: ~60 lines kept, and any recipe drift silently corrupts bench numbers.

## 7. Assumptions

- The bundle sits in the same directory as `exec_result.model_files[0]` · `bench/competitors/agent_competitor.py:146`
- The template's `PROBLEM_TYPE` matches its template (classification template → "classification"), as `CodeGeneratorAgent` selects the template by problem type · `pipeline_templates.py:122`
- The D-001 timestamp was typed by hand and is ~12s ahead of the clock · `decisions.md`

## 8. Not done and known gaps

- The NLP and timeseries templates are unchanged; the request named only classification and regression.
- Question: unseen categories encode as -1. That is fine for trees, but for LogisticRegression/SVC/LinearRegression, -1 is just another point on the ordinal axis. Do you want one-hot encoding for linear models?
- The bench was not re-run (it needs Ollama and OpenML data). Only an import check of `agent_competitor.py` was done.
- `agents/report.py:65` still prompts the LLM about "the predict script", but none is generated. This is pre-existing and was not touched.

## 9. Risks

| Risk | Where | Why it matters | Mitigation |
| ---- | ----- | -------------- | ---------- |
| Metrics shift slightly | `pipeline_templates.py` | Imputation stats now come from the train split, not the full df | Intended: it removes test-row leakage into imputation |
| Old bench rows are not comparable | `bench/results.db` | Earlier rows were scored with the replica (mode fallback, full-df fit) | Results are tagged by git SHA; compare within one SHA |
| Type mismatch on raw input | `pipeline_templates.py:116` | A caller passing ints for a column trained as strings may get a TypeError instead of -1 | Read raw rows from CSV, as the bench does |
| Debugger-rewritten scripts | `agents/debugger.py` | A full LLM rewrite may drop the bundle dump, so the bench reports `serialization` | The validator still passes; only the bench is affected |

## 10. How to verify

```bash
venv/Scripts/python.exe -m pytest tests -q
venv/Scripts/python.exe -m pytest tests/test_template_inference.py -q
```

Expected: `12 passed` and `2 passed` (both run this session).

## 11. How to undo

```bash
git checkout 278552cbce26525d89f488ceb547abcc8641abe5 -- pipeline_templates.py agents/executor_validator.py bench/competitors/agent_competitor.py bench/report.py README.md .gitignore
rm tests/test_template_inference.py
```

Side effects to reverse: none. No installs, migrations or config changes were made.

## 12. Reading order

1. `pipeline_templates.py:99-185`: the new preprocessing and artifact layout. Everything else follows from it.
2. `tests/test_template_inference.py`: how a caller loads and uses the bundle.
3. `agents/executor_validator.py:146-148`: why the bundle does not break the validator probe.
4. `bench/competitors/agent_competitor.py:146-170`: the bench as a real consumer of the bundle.
