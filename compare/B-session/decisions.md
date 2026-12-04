# readback session rb-20261204-0840-q7m
- started: 2026-12-04T08:40:47+05:30
- agent: claude-code
- model: claude-opus-5-5
- base_commit: 278552cbce26525d89f488ceb547abcc8641abe5
- already_dirty: none
- depth: standard
- task: Make the classification and regression templates save a reusable inference path that works on raw rows, including unseen category values. Keep the executor validator's model check passing. Add an offline test. Existing tests must still pass.

## D-001 · Keep trained_model.joblib as the bare estimator; add a second artifact inference_pipeline.joblib
- ts: 2026-12-04T08:43:24+05:30
- logged: live
- context: ExecutorValidator probes model_files[0] with np.zeros((1, n_features_in_)); the template's own probe does the same; agent_competitor loads model_files[0]
- options:
  - Save a full sklearn Pipeline as trained_model.joblib: one file, but zeros-array probes fail (ColumnTransformer selects columns by name) and the validator would need a new probe
  - Keep bare model in trained_model.joblib + new inference_pipeline.joblib: existing probes untouched, one extra file
- choice: Bare model + inference_pipeline.joblib
- reason: Keeps the validator's numeric model check meaningful without changing its probe; NLP/timeseries templates unaffected
- confidence: high
- reversible: easy
- files: pipeline_templates.py

## D-002 · inference_pipeline.joblib holds {"pipeline": sklearn Pipeline, "target_encoder": LabelEncoder|None}
- ts: 2026-12-04T08:43:24+05:30
- logged: live
- context: String class targets are label-encoded (XGBClassifier needs 0..k-1); a Pipeline alone returns codes, not labels
- options:
  - Pipeline only: predictions undecodable for string targets
  - Custom wrapper class: class lives in __main__ of the generated script, so it would not unpickle elsewhere
  - Plain dict of sklearn objects: picklable anywhere, consumer does pipeline.predict then inverse_transform
- choice: Plain dict
- reason: Only stdlib/sklearn types, loads from any process
- confidence: high
- reversible: easy
- files: pipeline_templates.py, bench/competitors/agent_competitor.py

## D-003 · Preprocessing becomes a ColumnTransformer fitted on the training split only
- ts: 2026-12-04T08:43:24+05:30
- logged: live
- context: Old code imputed/encoded on the full df before the split (test stats leaked into imputation); section markers must stay in order for CodeGenerator/Debugger
- options:
  - Keep pandas preprocessing on full df and separately build an inference transformer: two code paths that can drift
  - Define ColumnTransformer in PREPROCESSING, fit it inside Pipeline in MODEL TRAINING on X_train: one path for training, eval and inference
- choice: ColumnTransformer inside Pipeline
- reason: Training and inference use the identical fitted object; removes the split leak
- confidence: high
- reversible: moderate
- files: pipeline_templates.py

## D-004 · Unseen categories map to -1 via OrdinalEncoder(handle_unknown="use_encoded_value")
- ts: 2026-12-04T08:43:24+05:30
- logged: live
- context: Bench previously mapped unseen values to the most frequent training code (its own policy)
- options:
  - -1 sentinel: standard sklearn, distinct from any known code
  - Most-frequent fallback: needs custom code, hides unseen values among a real category
- choice: -1 sentinel
- reason: Built into sklearn, no custom picklable code; OrdinalEncoder sorts categories like LabelEncoder so known codes are unchanged
- confidence: medium
- reversible: easy
- files: pipeline_templates.py

## D-005 · Categorical branch = to object -> mode impute -> to str -> OrdinalEncoder; bool columns count as categorical
- ts: 2026-12-04T08:43:24+05:30
- logged: live
- context: pandas 3 reads text as StringDtype; SimpleImputer rejects StringDtype+bool mixes and <U arrays; old code did fillna then astype(str); bool columns were previously passed through raw
- options:
  - Skip the casts: fails on pandas 3 (verified in scratch prototype)
  - FunctionTransformer(np.asarray, dtype=object/str) around the imputer: picklable, reproduces old astype(str)
- choice: np.asarray casts; select_dtypes include ["object","string","category","bool"]
- reason: Matches old semantics, works on pandas 3, and bool becomes 0/1 codes as before
- confidence: medium
- reversible: easy
- files: pipeline_templates.py

## D-006 · Validator sorts trained_model.joblib first in model_files
- ts: 2026-12-04T08:43:24+05:30
- logged: live
- context: os.listdir order puts inference_pipeline.joblib before trained_model.joblib on NTFS; model_files[0] is what gets probed (and what bench loaded)
- options:
  - Pick a filename that sorts later: relies on unspecified listdir order
  - Sort model_files so trained_model.joblib is first: one line, deterministic
- choice: Sort in executor_validator
- reason: The validator's model check keeps probing the bare estimator
- confidence: high
- reversible: easy
- files: agents/executor_validator.py

## D-007 · Bench loads inference_pipeline.joblib and deletes _replicate_template_preprocessing
- ts: 2026-12-04T08:43:24+05:30
- logged: live
- context: The hand-copied recipe was the stated workaround for the missing inference path
- options:
  - Keep replica: duplicated logic now disagreeing with the templates
  - Use the shipped artifact: scores exactly what the agent ships
- choice: Use the artifact
- reason: Removes the duplication the user called out
- confidence: high
- reversible: easy
- files: bench/competitors/agent_competitor.py

## D-008 · Test drives ExecutorValidatorAgent.execute() instead of running the script directly
- ts: 2026-12-04T08:46:20+05:30
- logged: reconstructed
- context: The request requires the validator's model check to keep passing; a plain subprocess run would not exercise it or the model_files ordering
- options:
  - subprocess.run the filled script: simpler, skips validator checks
  - ExecutorValidatorAgent().execute(): runs the script with the project venv and applies the real checks; offline because no requirements file is passed
- choice: execute()
- reason: One test covers the template, the validator checks and D-006 ordering
- confidence: high
- reversible: easy
- files: tests/test_template_inference.py
