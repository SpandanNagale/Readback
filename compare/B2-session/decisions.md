# readback session rb-20261204-0920-p7m
- started: 2026-12-04T09:20:19+05:30
- agent: claude-code
- model: claude-opus-5-5
- base_commit: 278552cbce26525d89f488ceb547abcc8641abe5
- already_dirty: none
- depth: standard
- task: Make the classification and regression templates save a reusable inference path that works on raw rows (incl. unseen categories), keep the executor validator's model check passing, add an offline test, existing tests must pass.

## D-001 · Keep trained_model.joblib as the bare estimator; add a separate inference_pipeline.joblib
- ts: 2026-12-04T09:22:10+05:30
- logged: live
- context: ExecutorValidator._validate_model probes model_files[0] with model.predict(np.zeros((1, n_features_in_))); DebuggerAgent._is_template_pipeline keys on the literal MODEL_PATH line; bench loads model_files[0]
- options:
  - Replace trained_model.joblib with a full sklearn Pipeline: one artifact, but a name-based ColumnTransformer cannot predict on a numeric zeros array, so the validator probe fails
  - Keep the bare model and save a second artifact with the preprocessing: validator/debugger contracts untouched, two files to know about
- choice: Keep bare model + second artifact
- reason: Validator probe and debugger detection stay valid without changing their logic
- confidence: high
- reversible: easy
- files: pipeline_templates.py

## D-002 · Move template preprocessing into a sklearn ColumnTransformer fit on X_train
- ts: 2026-12-04T09:22:07+05:30
- logged: live
- context: PREPROCESSING section imputes/encodes the whole df in pandas with one reused LabelEncoder, so nothing fitted survives; bench re-implements it by hand
- options:
  - Keep pandas preprocessing and additionally fit a parallel ColumnTransformer for inference: smallest training-path change, but two copies of the recipe that can drift
  - Replace imputation/encoding with SimpleImputer+OrdinalEncoder in a ColumnTransformer, fit on X_train only, reused at inference: one source of truth; imputation stats now come from train rows only, so metrics can shift slightly
- choice: ColumnTransformer as the single preprocessing path
- reason: Training and inference cannot diverge if they are the same fitted object
- confidence: high
- reversible: moderate
- files: pipeline_templates.py

## D-003 · Inference artifact is a dict {"pipeline", "target_encoder"} of stock sklearn objects
- ts: 2026-12-04T09:22:19+05:30
- logged: live
- context: Classification targets are label-encoded (XGBClassifier needs 0..k-1), so pipeline.predict returns codes, not labels; generated script runs as __main__, so any custom class it defines would not unpickle elsewhere
- options:
  - Custom wrapper class with predict() that decodes: nicest API, but pickled as __main__.X and unloadable from other code
  - Stop encoding the target: Pipeline returns labels directly, but breaks XGBClassifier on string labels
  - Dict of a sklearn Pipeline plus the fitted target LabelEncoder (None for regression / numeric targets): loads anywhere with sklearn, caller decodes with inverse_transform
- choice: Dict bundle
- reason: Only stock sklearn objects get pickled, so it loads in any process with sklearn installed
- confidence: medium
- reversible: easy
- files: pipeline_templates.py

## D-004 · Unseen categories map to -1 via OrdinalEncoder(handle_unknown="use_encoded_value")
- ts: 2026-12-04T09:22:19+05:30
- logged: live
- context: Raw rows at inference may carry category values never seen in training
- options:
  - Map unseen to the most frequent training code (bench's current policy): looks like a real category to the model
  - Map unseen to -1: built into OrdinalEncoder, distinct from every seen code
- choice: -1 via OrdinalEncoder
- reason: Zero custom code and does not pretend an unseen value is the mode
- confidence: medium
- reversible: easy
- files: pipeline_templates.py

## D-005 · Categorical columns = every non-numeric column (select_dtypes(exclude=number))
- ts: 2026-12-04T09:22:19+05:30
- logged: live
- context: pandas 3.0.2 in venv reads strings as 'str' dtype; include=['object'] only matches them via a deprecated compat path; bool columns used to pass through unencoded
- options:
  - Keep include=['object','category']: deprecated under pandas 3, and bool/other columns would be silently dropped by the ColumnTransformer
  - exclude=[np.number]: catches str/object/category/bool in one rule
- choice: exclude=[np.number]
- reason: Every feature column lands in exactly one branch, so nothing is silently dropped
- confidence: high
- reversible: easy
- files: pipeline_templates.py

## D-006 · Validator probes trained_model.joblib first, regardless of directory order
- ts: 2026-12-04T09:23:51+05:30
- logged: live
- context: ExecutorValidator collects model files via os.listdir and probes model_files[0] with np.zeros; inference_pipeline.joblib sorts before trained_model.joblib alphabetically (NTFS listdir order), and the dict bundle has no predict(), so the probe would fail; bench also takes model_files[0]
- options:
  - Name the bundle so it sorts after trained_model (e.g. trained_model_inference.joblib): no validator change, but correctness depends on listdir order, which is unspecified on Linux
  - Leave the bundle out of model_files by using a non-model extension: hides a real artifact from ExecutionResult.model_files
  - Sort model_files so trained_model.joblib is first: one line in the validator, deterministic everywhere
- choice: Sort trained_model.joblib first
- reason: Deterministic on every filesystem; keeps the bundle visible in model_files
- confidence: high
- reversible: easy
- files: agents/executor_validator.py

## D-007 · Test runs the filled script through ExecutorValidatorAgent.execute, then predicts held-out raw rows
- ts: 2026-12-04T09:24:10+05:30
- logged: live
- context: Need an offline test that fills a template with a small CSV, runs it, predicts on held-out raw rows, and shows the validator's model check still passes
- options:
  - subprocess.run the script directly and assert on files: simpler, but does not exercise the validator checks the user asked to keep passing
  - ExecutorValidatorAgent().execute({"pipeline": path}, output_dir=tmp): runs the real validator (model probe, template probe, success) offline since dataset.csv is pre-placed and no requirements file is passed; no Ollama call happens in execute
- choice: ExecutorValidatorAgent.execute
- reason: One run covers both the inference artifact and the validator contract
- confidence: high
- reversible: easy
- files: tests/test_template_inference.py

## D-008 · Bench scores via inference_pipeline.joblib and deletes _replicate_template_preprocessing
- ts: 2026-12-04T09:25:08+05:30
- logged: live
- context: bench/competitors/agent_competitor.py hand-copies the old template preprocessing; with the bundle it is both redundant and now wrong (templates fit on X_train, encode unseen as -1)
- options:
  - Keep the replica and update it to match the new recipe: two copies again
  - Load the bundle and predict on raw X_test, round-tripped through CSV so dtypes match what the generated script saw at training
- choice: Load the bundle, CSV round-trip X_test
- reason: The agent's own artifact is scored, so the bench measures what the agent ships
- confidence: medium
- reversible: easy
- files: bench/competitors/agent_competitor.py
