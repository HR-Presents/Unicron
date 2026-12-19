# Quick start

For an already provisioned UNICRON installation, open Ubuntu and run:

```bash
cd ~/Unicron
./unicron start
./unicron status
./unicron open
```

The workspace is at http://127.0.0.1:5176/commercial.html. Wait for model, backend and frontend readiness. Start in Local mode and ask for an explanation of a familiar topic. Upload a non-sensitive sample document, select Knowledge and ask a question whose answer you can verify. Inspect the citation and source excerpt. Try a small CSV and compare the calculated totals against the original data. Use external modes only after reviewing the consent notice. Stop the services with `./unicron stop`.

If startup fails, see [Troubleshooting](TROUBLESHOOTING.md). This guide is not a fresh installation procedure.
