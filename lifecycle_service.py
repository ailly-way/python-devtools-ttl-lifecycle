import argparse
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List

from infrai_client import InfraiClient


@dataclass(frozen=True)
class BuildEvent:
    build_id: str
    finished_at: datetime
    artifact_key: str


@dataclass(frozen=True)
class ReleaseOperation:
    release_id: str
    build_id: str
    channel: str


@dataclass(frozen=True)
class Diagnostic:
    build_id: str
    artifact_key: str
    expires_at: datetime
    action: str


def expiry_for(event: BuildEvent, ttl_hours: int = 24) -> datetime:
    return event.finished_at + timedelta(hours=ttl_hours)


def diagnose(event: BuildEvent, now: datetime, ttl_hours: int = 24) -> Diagnostic:
    expires = expiry_for(event, ttl_hours)
    action = "expire-now" if now >= expires else "retain"
    return Diagnostic(event.build_id, event.artifact_key, expires, action)


def configure_policy(client: InfraiClient, bucket: str, sweep_url: str, ttl_days: int = 1) -> None:
    client.create_bucket(bucket)
    client.set_lifecycle(bucket, [{"id": "throwaway-builds", "status": "Enabled", "expiration": {"days": ttl_days}}])
    client.create_sweep("0 * * * *", sweep_url)


def run_demo() -> List[Diagnostic]:
    event = BuildEvent("build-1042", datetime.now(timezone.utc) - timedelta(hours=2), "builds/build-1042.zip")
    release = ReleaseOperation("release-77", event.build_id, "staging")
    result = diagnose(event, datetime.now(timezone.utc))
    print({"release": release.release_id, "channel": release.channel, "diagnostic": result.action, "artifact": result.artifact_key})
    return [result]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Configure artifact expiry and an hourly cleanup sweep.")
    parser.add_argument("--bucket", required=True, help="Name of the bucket to create")
    parser.add_argument("--sweep-url", required=True, help="Deployed cleanup route to schedule")
    args = parser.parse_args()
    configure_policy(InfraiClient(), args.bucket, args.sweep_url)
    run_demo()
