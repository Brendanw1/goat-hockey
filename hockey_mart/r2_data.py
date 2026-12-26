"""r2_data.py — keep a copy of the data git no longer holds, in a private R2 prefix.

The repository went public with the data removed from every commit:
hockey_mart/data/, the receipts database and the model binaries are about
1.8 GB, and part of that can never be fetched again (the BDL trial ended on
2026-11-21). This puts all of it under hockey-data/ in the same private bucket
the site reads from, beside a manifest of sha256 digests, and brings it back.

    python r2_data.py push                  # upload what is new or changed, then verify
    python r2_data.py push --dry-run        # list what would be uploaded
    python r2_data.py pull                  # restore into this checkout what is missing or differs
    python r2_data.py pull --to OTHER_DIR   # restore into another folder
    python r2_data.py pull --dry-run

Rules. Nothing is ever deleted, locally or remotely. The prefix is
hockey-data/; the site's hockey/ prefix, the exact mirror r2_sync.py keeps,
is never listed or touched. Every upload is a single-part put, so R2's ETag is
the object's md5, and it is checked against the local file. The bucket is
private: the site signs every read, and so does this. Credentials come from
the repo's .env (gitignored), the same four variables r2_sync.py reads, and
are never printed.
"""

import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.config import Config

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r2_sync import load_env  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ("hockey_mart/data", "hockey_mart/nhl_state.db", "hockey_mart/models")
PREFIX = "hockey-data"
MANIFEST = f"{PREFIX}/manifest.json"
SKIP = {"BAKE_LOCK"}
WORKERS = 8


def digest(path: Path, algo: str, hexdigits: int) -> str:
    h = hashlib.new(algo)
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:hexdigits]


def sha256(path: Path) -> str:
    return digest(path, "sha256", 64)


def md5(path: Path) -> str:
    return digest(path, "md5", 32)


def local_files(root: Path) -> list[Path]:
    out = []
    for src in SOURCES:
        p = root / src
        if p.is_file():
            out.append(p)
        elif p.is_dir():
            out.extend(f for f in sorted(p.rglob("*")) if f.is_file() and f.name not in SKIP)
    return out


def client(env: dict):
    missing = [k for k in ("R2_ENDPOINT", "R2_BUCKET_NAME", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY") if not env.get(k)]
    if missing:
        sys.exit(f"missing {', '.join(missing)} in env or .env")
    s3 = boto3.client(
        "s3",
        endpoint_url=env["R2_ENDPOINT"],
        aws_access_key_id=env["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=env["R2_SECRET_ACCESS_KEY"],
        config=Config(max_pool_connections=WORKERS * 2, retries={"max_attempts": 10, "mode": "adaptive"}),
    )
    return s3, env["R2_BUCKET_NAME"]


def remote_manifest(s3, bucket: str) -> dict:
    try:
        body = s3.get_object(Bucket=bucket, Key=MANIFEST)["Body"].read()
    except s3.exceptions.NoSuchKey:
        return {"files": {}}
    doc = json.loads(body)
    return {"generated": doc.get("generated"), "files": doc.get("files", {})}


def remote_etags(s3, bucket: str) -> dict[str, str]:
    out = {}
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=f"{PREFIX}/"):
        for obj in page.get("Contents", []):
            out[obj["Key"]] = obj["ETag"].strip('"')
    return out


def push(args) -> None:
    s3, bucket = client(load_env())
    t0 = time.time()
    files = local_files(ROOT)
    local = {p.relative_to(ROOT).as_posix(): p for p in files}
    shas = {k: sha256(p) for k, p in local.items()}
    remote = remote_manifest(s3, bucket)["files"]
    plan = sorted(k for k, p in local.items() if remote.get(k, {}).get("sha256") != shas[k])
    size = sum(local[k].stat().st_size for k in plan)
    print(f"local: {len(local)} files, {sum(p.stat().st_size for p in local.values()) / 2**30:.2f} GB; "
          f"remote manifest: {len(remote)} files; to upload: {len(plan)} files, {size / 2**30:.2f} GB ({time.time() - t0:.0f}s)")
    if args.dry_run:
        for k in plan[:15]:
            print("  put", k)
        if len(plan) > 15:
            print(f"  … {len(plan) - 15} more")
        return

    def put(key: str) -> str | None:
        body = local[key].read_bytes()
        etag = s3.put_object(Bucket=bucket, Key=f"{PREFIX}/{key}", Body=body)["ETag"].strip('"')
        return None if etag == hashlib.md5(body).hexdigest() else f"{key}: R2 md5 {etag} != local"

    failed, t1 = [], time.time()
    with ThreadPoolExecutor(WORKERS) as ex:
        futures = {ex.submit(put, k): k for k in plan}
        for i, fut in enumerate(as_completed(futures), 1):
            try:
                err = fut.result()
            except Exception as e:  # noqa: BLE001 — collected; the run fails below
                err = f"{futures[fut]}: {e}"
            if err:
                failed.append(err)
            if i % 200 == 0:
                print(f"  {i}/{len(plan)} uploaded ({time.time() - t1:.0f}s)", flush=True)
    if failed:
        sys.exit(f"FAILED: {len(failed)} uploads; the manifest was not written.\n  " + "\n  ".join(failed[:10]))

    manifest = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "note": "sha256 of every file under the repo root, as pushed by hockey_mart/r2_data.py. Nothing here is ever deleted.",
        "files": {k: {"bytes": local[k].stat().st_size, "sha256": shas[k]} for k in sorted(local)},
    }
    s3.put_object(Bucket=bucket, Key=MANIFEST, Body=json.dumps(manifest, separators=(",", ":")).encode())

    etags = remote_etags(s3, bucket)
    local_md5 = {f"{PREFIX}/{k}": md5(p) for k, p in local.items()}
    bad = [k for k, m in local_md5.items() if etags.get(k) != m]
    extra = sorted(k for k in etags if k not in local_md5 and k != MANIFEST)
    print(f"done: {len(plan)} uploaded; verified {len(local_md5) - len(bad)} of {len(local_md5)} files against R2; "
          f"remote objects not in this checkout (left alone): {len(extra)} ({time.time() - t0:.0f}s total)")
    if bad:
        sys.exit("these files differ on R2 after the upload:\n  " + "\n  ".join(bad[:10]))


def pull(args) -> None:
    s3, bucket = client(load_env())
    root = Path(args.to).resolve() if args.to else ROOT
    files = remote_manifest(s3, bucket)["files"]
    if not files:
        sys.exit(f"no manifest under {MANIFEST}: nothing has been pushed")
    plan = []
    for k, meta in sorted(files.items()):
        p = root / k
        if not p.exists() or p.stat().st_size != meta["bytes"] or sha256(p) != meta["sha256"]:
            plan.append(k)
    size = sum(files[k]["bytes"] for k in plan)
    print(f"manifest: {len(files)} files; to restore into {root}: {len(plan)} files, {size / 2**30:.2f} GB")
    if args.dry_run:
        for k in plan[:15]:
            print("  get", k)
        return

    def get(key: str) -> str | None:
        p = root / key
        p.parent.mkdir(parents=True, exist_ok=True)
        body = s3.get_object(Bucket=bucket, Key=f"{PREFIX}/{key}")["Body"].read()
        if hashlib.sha256(body).hexdigest() != files[key]["sha256"]:
            return f"{key}: downloaded bytes do not match the manifest"
        p.write_bytes(body)
        return None

    failed = []
    with ThreadPoolExecutor(WORKERS) as ex:
        futures = {ex.submit(get, k): k for k in plan}
        for fut in as_completed(futures):
            try:
                err = fut.result()
            except Exception as e:  # noqa: BLE001 — collected; the run fails below
                err = f"{futures[fut]}: {e}"
            if err:
                failed.append(err)
    if failed:
        sys.exit(f"FAILED: {len(failed)} downloads\n  " + "\n  ".join(failed[:10]))
    print(f"done: {len(plan)} files restored, each checked against its sha256")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=("push", "pull"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--to", default="", help="pull into this folder instead of the repository")
    args = ap.parse_args()
    (push if args.command == "push" else pull)(args)


if __name__ == "__main__":
    main()
