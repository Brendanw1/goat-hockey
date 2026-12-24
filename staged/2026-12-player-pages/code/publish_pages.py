"""Upload only the player-page data files, with r2_sync's gzip and md5 rules. Backs up live copies. No deletions."""
import gzip, sys, boto3
from pathlib import Path
from botocore.config import Config
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT / "hockey_mart"))
import r2_sync as R
env = R.load_env(); go = "--go" in sys.argv
s3 = boto3.client("s3", endpoint_url=env["R2_ENDPOINT"], aws_access_key_id=env["R2_ACCESS_KEY_ID"], aws_secret_access_key=env["R2_SECRET_ACCESS_KEY"], config=Config(retries={"max_attempts": 5}))
b = env["R2_BUCKET_NAME"]; keep = ROOT / "staged/2026-12-player-pages/backup_live"; keep.mkdir(exist_ok=True)
allow = ["linemates", "xg", "rapm", *[f"box_season_{y}" for y in range(2010, 2027)], "box_seasons", "season_games", "players"]
remote = R.remote_etags(s3, b, R.PREFIX + "/"); n_up = 0
for n in allow:
    k = f"{R.PREFIX}/{n}.json.gz"; new = gzip.compress((R.LOCAL / f"{n}.json").read_bytes(), 9, mtime=0)
    assert k in remote, f"{k} is not live; not adding new files"
    if remote[k] == R.md5(new): print("same", n); continue
    f = keep / f"{n}.json.gz"
    if not f.exists(): f.write_bytes(s3.get_object(Bucket=b, Key=k)["Body"].read())
    if go: assert s3.put_object(Bucket=b, Key=k, Body=new)["ETag"].strip('"') == R.md5(new)
    n_up += 1; print("uploaded" if go else "would upload", n, f.stat().st_size, "->", len(new))
print("total", n_up)
