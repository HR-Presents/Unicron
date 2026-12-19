# Troubleshooting

| Symptom | Action |
|---|---|
| Workspace unavailable | Run `./unicron status`; inspect startup logs. |
| Model fails to start | Check `nvidia-smi`, GPU memory and model cache; close competing GPU workloads. |
| Unauthorized API request | Check local key configuration without printing the secret. |
| External request rejected | Review consent and clear private document selection. |
| Gemini unavailable | Check credentials, connectivity and provider quota. |
| Evidence-only research | Inspect evidence and source coverage; retry a narrower question. |
| No document answer | Confirm indexing, selection and extractable text. |
| Voice unavailable | Check microphone permission, audio input and local speech assets. |
| Unexpected statistics | Inspect column types, missing values and units; compare with source data. |

Reference logs: `~/Unicron/logs/universal`. Use `./unicron restart` after correcting configuration. Preserve logs and backups before repair. Redact secrets, private queries and document excerpts before sharing diagnostics. Never delete the data directory as a generic troubleshooting step.
