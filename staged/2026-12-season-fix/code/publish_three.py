"""Upload only rapm, lines_xg and linemates, with r2_sync's own gzip and md5 rules. No deletions."""
import gzip, sys, boto3
from pathlib import Path
from botocore.config import Config
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "hockey_mart"))
import r2_sync as R
env = R.load_env()
s3 = boto3.client("s3", endpoint_url=env["R2_ENDPOINT"], aws_access_key_id=env["R2_ACCESS_KEY_ID"], aws_secret_access_key=env["R2_SECRET_ACCESS_KEY"], config=Config(retries={"max_attempts": 5}))
b = env["R2_BUCKET_NAME"]; keep = ROOT / "staged/2026-12-season-fix/backup_live"; keep.mkdir(exist_ok=True)
for n in ("rapm", "lines_xg", "linemates"):
    k = f"{R.PREFIX}/{n}.json.gz"
    old = s3.get_object(Bucket=b, Key=k)["Body"].read()
    if not (keep / f"{n}.json.gz").exists(): (keep / f"{n}.json.gz").write_bytes(old)
    new = gzip.compress((R.LOCAL / f"{n}.json").read_bytes(), 9, mtime=0)
    print(k, "live", R.md5(old)[:8], "new", R.md5(new)[:8], len(old), len(new), end=" ")
    if "--go" in sys.argv:
        assert s3.put_object(Bucket=b, Key=k, Body=new)["ETag"].strip('"') == R.md5(new); print("uploaded", end="")
    print()
