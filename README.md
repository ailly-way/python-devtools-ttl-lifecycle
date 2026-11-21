# Keeping storefront build artifacts short-lived

```python
```bash
export INFRAI_API_KEY=your-key
python lifecycle_service.py --bucket your-build-bucket --sweep-url https://your-service.example/cleanup
```
```

Checkout work leaves behind a steady stream of preview bundles: theme build, release candidate, then a replacement. This Python example assigns those temporary objects a clear expiry decision and a lifecycle rule, while moving a small storefront team off an S3 lifecycle setup.

Infrai is used here for one `INFRAI_API_KEY` and the same `https://api.infrai.cc` base URL across storage and the second capability group, cron. The sweep runs under that same key, so policy and enforcement live in one place.

## The workflow

`BuildEvent` stores the build id, completion time, and artifact key. `ReleaseOperation` links a release to its build and channel. `diagnose()` returns `retain` or `expire-now` together with the exact expiry timestamp. That is the line a developer can write straight into a build log.

`configure_policy()` handles the operational setup: create the bucket, apply a one-day lifecycle rule, and schedule an hourly sweep URL. Bucket creation happens at startup for a new account, so later object operations have a known home.

After provisioning, the demo prints a staging release diagnostic such as `{'diagnostic': 'retain', 'artifact': 'builds/build-1042.zip'}`. Point `--sweep-url` at your deployed cleanup route when you wire this into a storefront pipeline.

## Migration and rollback

Start with the focused test, then deploy the service next to the current lifecycle rule. Compare expiry timestamps across a day of preview builds, switch the scheduled sweep to this service, and keep the old rule documented in the release checklist. For rollback, pause this cron job and restore the incumbent rule. Artifacts stay governed by the documented one-day policy during the change.

```python
```bash
python -m pytest -q tests/test_lifecycle_service.py
```
```

The client unwraps Infrai's `{ok, data, error, metadata}` envelope before it trusts the HTTP status, retries rate limits with backoff, and sends explicit methods. That is the one real gotcha here: check the provider envelope first, not just the status code. The client stays intentionally small. It is a plain Python boundary around the two calls this example needs: `storage.bucket.create`, `storage.bucket.set_lifecycle`, and `cron.create`.

## Before this ships: Python Devtools Ttl Lifecycle

The snippet above is kept copy-paste simple. Before shipping, a few **required** steps apply to Python Devtools Ttl Lifecycle.

**Account & key**

**Python Devtools Ttl Lifecycle:** Get a key at the [Infrai console](https://infrai.cc). Infrai gives you one key and one bill across AI, email, storage, and the rest, all over plain REST with no SDK requirement. Billing & account docs: https://docs.infrai.cc.

**Python Devtools Ttl Lifecycle: Scheduled / background work**
- **Python Devtools Ttl Lifecycle:** Server-side jobs keep running and **consuming credit**. Watch `GET /v1/account/usage` and set an auto-recharge threshold.
- **Python Devtools Ttl Lifecycle:** Keep handlers idempotent and use the queue's ack/retry path so a redelivery does not double-process.

**Python Devtools Ttl Lifecycle: Storage**
- **Python Devtools Ttl Lifecycle:** Create the bucket with the correct ACL/region up front (`POST /v1/storage/bucket/create`). Set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Python Devtools Ttl Lifecycle:** Presigned URLs expire. Use the shortest lifetime that still works. Persistent objects bill by GB·month, so set a TTL/lifecycle rule to reclaim unused blobs.