"""Where the voice clips live, and the short-lived links that play them.

Two clips per objection: q/<id>.mp3 (the buyer says the objection) and a/<id>.mp3 (the model answer).
- The 10 free objections ship inside the app as theme assets: _/theme/vo/<id>-q.mp3 and <id>-a.mp3.
- The 990 paid ones sit in a PRIVATE Cloudflare R2 bucket under core/q/<id>.mp3 and core/a/<id>.mp3
  (upload: sales-objections-pack/tools/upload_r2.py). The app signs a link for one file at a time (AWS Signature
  V4 presigned URL, which R2 speaks), valid for a few hours, and only for someone who owns the pack.

Setup (App Secrets in the Anvil editor): r2_url = r2://<access key id>:<secret access key>@<account id>/<bucket>
For local testing only, Admin -> Pack can set a public base address instead (anyone with a link could download).
Same signing code as Spoken Miles (sayback-app/server_code/Audio.py), checked against AWS's published example.
"""
import datetime as dt
import hashlib
import hmac
import urllib.parse

from . import common as C

PLAY_HOURS = 6
PREFIX = "core/"
EMPTY_HASH = "UNSIGNED-PAYLOAD"


def _secret(name):
    try:
        import anvil.secrets
        return anvil.secrets.get_secret(name) or ""
    except Exception:  # no Secrets service, or the secret isn't set yet
        return ""


def parse_r2(url):
    """'r2://KEY:SECRET@ACCOUNT/BUCKET' -> dict, or None when it doesn't look right."""
    url = (url or "").strip()
    if not url.startswith("r2://") or "@" not in url:
        return None
    cred, _, where = url[5:].rpartition("@")
    key, _, secret = cred.partition(":")
    account, _, bucket = where.partition("/")
    bucket = bucket.strip("/")
    if not (key and secret and account and bucket):
        return None
    return {"key": key, "secret": secret, "account": account, "bucket": bucket,
            "host": "%s.r2.cloudflarestorage.com" % account, "region": "auto"}


def _sign(key, msg):
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def presign(cfg, method, path, expires, when=None, service="s3"):
    """A presigned URL (AWS Signature Version 4, query-string auth). path is the URL path ('/bucket/key')."""
    when = when or dt.datetime.now(dt.timezone.utc)
    amz_date = when.strftime("%Y%m%dT%H%M%SZ")
    day = amz_date[:8]
    scope = "%s/%s/%s/aws4_request" % (day, cfg["region"], service)
    params = {"X-Amz-Algorithm": "AWS4-HMAC-SHA256", "X-Amz-Credential": "%s/%s" % (cfg["key"], scope),
              "X-Amz-Date": amz_date, "X-Amz-Expires": str(int(expires)), "X-Amz-SignedHeaders": "host"}

    def q(v):
        return urllib.parse.quote(str(v), safe="-_.~")
    canonical_query = "&".join("%s=%s" % (q(k), q(params[k])) for k in sorted(params))
    canonical_path = urllib.parse.quote(path, safe="/-_.~")
    canonical = "\n".join([method, canonical_path, canonical_query, "host:%s\n" % cfg["host"], "host", EMPTY_HASH])
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode("utf-8")).hexdigest()])
    k = _sign(("AWS4" + cfg["secret"]).encode("utf-8"), day)
    for part in (cfg["region"], service, "aws4_request"):
        k = _sign(k, part)
    signature = hmac.new(k, to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    return "https://%s%s?%s&X-Amz-Signature=%s" % (cfg["host"], canonical_path, canonical_query, signature)


def public_base():
    base = str(C.get_setting("audio_base") or "").strip()
    return base.rstrip("/") + "/" if base.startswith(("http://", "https://")) else ""


def status():
    """How the paid clips are set up: 'r2' (private, signed links), 'public' (a test address) or 'none'."""
    if parse_r2(_secret("r2_url")):
        return "r2"
    if public_base():
        return "public"
    return "none"


def free_urls(oid):
    return {"q": "_/theme/vo/%s-q.mp3" % oid, "a": "_/theme/vo/%s-a.mp3" % oid}


def paid_urls(oid):
    """Links for one paid objection's two clips, or None when audio isn't set up (the page then reads the text with
    the browser's own voice)."""
    cfg = parse_r2(_secret("r2_url"))
    if cfg:
        return {k: presign(cfg, "GET", "/%s/%s%s/%s.mp3" % (cfg["bucket"], PREFIX, k, oid), PLAY_HOURS * 3600)
                for k in ("q", "a")}
    base = public_base()
    if base:
        return {k: "%s%s%s/%s.mp3" % (base, PREFIX, k, urllib.parse.quote(oid)) for k in ("q", "a")}
    return None
