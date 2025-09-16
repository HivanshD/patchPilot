import os, json, requests, time

API = "https://api.github.com"

def gh_headers():
    tok = os.environ.get("GITHUB_TOKEN")
    return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}

def get_event():
    path = os.environ.get("GITHUB_EVENT_PATH")
    with open(path, "r") as f:
        return json.load(f)

def pr_context():
    ev = get_event()
    pr = ev.get("pull_request", ev)
    repo = os.environ.get("GITHUB_REPOSITORY") or ev["repository"]["full_name"]
    number = pr["number"]
    return repo, number, pr

def list_changed_files(repo, number):
    out = []
    page = 1
    while True:
        r = requests.get(f"{API}/repos/{repo}/pulls/{number}/files", headers=gh_headers(), params={"page": page, "per_page": 100})
        r.raise_for_status()
        items = r.json()
        out += items
        if len(items) < 100: break
        page += 1
    return out

def create_comment(repo, number, body):
    r = requests.post(f"{API}/repos/{repo}/issues/{number}/comments", headers=gh_headers(), json={"body": body})
    r.raise_for_status()
    return r.json()

def add_labels(repo, number, labels):
    r = requests.post(f"{API}/repos/{repo}/issues/{number}/labels", headers=gh_headers(), json={"labels": labels})
    if r.status_code not in (200,201):
        # ignore errors for permissions
        pass

def get_repo_languages(repo):
    r = requests.get(f"{API}/repos/{repo}/languages", headers=gh_headers())
    if r.status_code == 200:
        return list(r.json().keys())
    return []
