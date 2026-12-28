#!/usr/bin/env python3
"""Build the Cloudflare Pages *direct upload* script for the Heritage Quiz Show.

Usage (from the repo root):
    python3 tools/deploy/build_cf_deploy.py index.html -o /tmp/cf-deploy.js [--message "why"]

It writes a JavaScript file that contains the page (base64) and its content hash, but NO
credentials. The JavaScript is meant to be run inside an authenticated Cloudflare tool that
provides two things: a Cloudflare API client called as cloudflare.request({method, path, headers, body})
and the variable accountId. That is how the show was first deployed on 27 Dec 2026.

The script, when run there:
  1. asks for a short-lived upload token for the Pages project,
  2. asks which of the file hashes Cloudflare does not have yet (check-missing),
  3. uploads the file if it is missing,
  4. confirms the hashes (upsert-hashes),
  5. creates a deployment on branch "main" with manifest {"/index.html": <hash>}.

Hash rule (Cloudflare Pages direct upload): blake3(base64(file bytes) + file extension) as hex,
first 32 characters. Needs the blake3 Python package (see tools/requirements.txt).

Deploying publishes the show. Never run the generated script without Alex's explicit approval.
"""
import argparse, base64, json, sys

PROJECT = "heritage-quiz-show"


def pages_hash(data: bytes, ext: str = "html"):
    try:
        import blake3
    except ImportError:
        sys.exit("The 'blake3' package is missing: pip install -r tools/requirements.txt")
    b64 = base64.b64encode(data).decode("ascii")
    return b64, blake3.blake3((b64 + ext).encode("ascii")).hexdigest()[:32]


TEMPLATE = r"""async () => {
const name = __PROJECT__;
const B64 = __B64__;
const H = __H__;
const out = {};
const t = await cloudflare.request({method: 'GET', path: `/accounts/${accountId}/pages/projects/${name}/upload-token`});
const auth = {Authorization: 'Bearer ' + t.result.jwt};
const miss = await cloudflare.request({method: 'POST', path: '/pages/assets/check-missing', headers: auth, body: {hashes: [H]}});
out.missing = miss.result;
if (miss.result.length) {
  await cloudflare.request({method: 'POST', path: '/pages/assets/upload', headers: auth,
    body: [{key: H, value: B64, metadata: {contentType: 'text/html'}, base64: true}]});
}
await cloudflare.request({method: 'POST', path: '/pages/assets/upsert-hashes', headers: auth, body: {hashes: [H]}});
const fd = new FormData();
fd.append('manifest', JSON.stringify({'/index.html': H}));
fd.append('branch', 'main');
fd.append('commit_message', __MESSAGE__);
const d = await cloudflare.request({method: 'POST', path: `/accounts/${accountId}/pages/projects/${name}/deployments`, body: fd});
out.deploy = {id: d.result.id, url: d.result.url, stage: d.result.latest_stage};
return out;
}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", nargs="?", default="index.html")
    ap.add_argument("-o", "--out", default="cf-deploy.js")
    ap.add_argument("--project", default=PROJECT)
    ap.add_argument("--message", default="Heritage Quiz Show update")
    a = ap.parse_args()
    data = open(a.html, "rb").read()
    if b'name="robots" content="noindex,nofollow"' not in data:
        sys.exit('refusing: the file has no <meta name="robots" content="noindex,nofollow">')
    if b"heritageQuizShow.v1" not in data:
        sys.exit("refusing: the localStorage key heritageQuizShow.v1 is missing")
    b64, h = pages_hash(data)
    js = (TEMPLATE.replace("__PROJECT__", json.dumps(a.project)).replace("__B64__", json.dumps(b64))
          .replace("__H__", json.dumps(h)).replace("__MESSAGE__", json.dumps(a.message)))
    open(a.out, "w", encoding="utf-8").write(js)
    print(f"wrote {a.out}: {len(data)} bytes, pages hash {h}, project {a.project}")


if __name__ == "__main__":
    main()
