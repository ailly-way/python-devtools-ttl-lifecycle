# Keeping storefront build artifacts short-lived

Checkout work produces a steady stream of preview bundles: a theme build, a release candidate, then a replacement. This Python example gives those throwaway objects a clear expiry decision and a lifecycle rule while moving a small storefront team from an S3 lifecycle setup.

The service uses one `INFRAI_API_KEY` and the same `https://api.infrai.cc` base URL for storage and the second capability group, cron. The sweep is scheduled with that same key, so the policy and its enforcement stay together.

## The workflow

`BuildEvent` records the build id, completion time, and artifact key. `ReleaseOperation` ties a release to its build and channel. `diagnose()` returns `retain` or `expire-now` plus the exact expiry timestamp, which is the message a developer can put in a build log.

`configure_policy()` performs the operational setup: it creates the bucket, applies a one-day lifecycle rule, and schedules an hourly sweep URL. Creating the bucket is part of startup for a new account; object operations then have a known home.

```bash
export INFRAI_API_KEY=your-key
python lifecycle_service.py --bucket your-build-bucket --sweep-url https://your-service.example/cleanup
```

After provisioning, the demo prints a staging release diagnostic such as `{'diagnostic': 'retain', 'artifact': 'builds/build-1042.zip'}`. Point `--sweep-url` at your deployed cleanup route when wiring this into a storefront pipeline.

## Migration and rollback

Run the focused test first, then deploy the service beside the incumbent lifecycle rule. Compare expiry timestamps for a day of preview builds, switch the scheduled sweep to this service, and keep the old rule documented in the release checklist. To roll back, pause this cron job and restore the incumbent rule; artifacts remain governed by the documented one-day policy during the change.

```bash
python -m pytest -q tests/test_lifecycle_service.py
```

The client decodes Infrai's `{ok, data, error, metadata}` envelope before considering the HTTP status, retries rate limits with backoff, and sends explicit methods. It is intentionally a plain Python boundary around the two calls used by this example: `storage.bucket.create`, `storage.bucket.set_lifecycle`, and `cron.create`.

## Before this ships: Python Devtools Ttl Lifecycle

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Python Devtools Ttl Lifecycle.

**Account & key**

**Python Devtools Ttl Lifecycle:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Devtools Ttl Lifecycle: Scheduled / background work**
- **Python Devtools Ttl Lifecycle:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Python Devtools Ttl Lifecycle:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.

**Python Devtools Ttl Lifecycle: Storage**
- **Python Devtools Ttl Lifecycle:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Python Devtools Ttl Lifecycle:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
