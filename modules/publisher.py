import os, requests

def _base():
    return f"https://graph.facebook.com/{os.getenv('META_GRAPH_VERSION','v23.0')}"

def publish_instagram(post, public_media_url):
    token = os.getenv("META_ACCESS_TOKEN", "").strip()
    account = os.getenv("META_INSTAGRAM_ACCOUNT_ID", "").strip()
    if not token or not account:
        raise RuntimeError("Add META_ACCESS_TOKEN and META_INSTAGRAM_ACCOUNT_ID to .env.")
    if not public_media_url or not public_media_url.startswith("https://"):
        raise RuntimeError("Instagram needs a publicly reachable HTTPS media URL. Configure PUBLIC_MEDIA_BASE_URL and host generated_media.")
    url = _base() + f"/{account}/media"
    data = {"image_url": public_media_url, "caption": post["caption"] + "\n\n" + post["hashtags"],
            "access_token": token}
    r = requests.post(url, data=data, timeout=60); r.raise_for_status()
    container = r.json()["id"]
    r = requests.post(_base() + f"/{account}/media_publish",
        data={"creation_id": container, "access_token": token}, timeout=60)
    r.raise_for_status()
    return str(r.json())

def publish_facebook(post, public_media_url):
    token = os.getenv("META_ACCESS_TOKEN", "").strip()
    page = os.getenv("META_PAGE_ID", "").strip()
    if not token or not page:
        raise RuntimeError("Add META_ACCESS_TOKEN and META_PAGE_ID to .env.")
    if not public_media_url or not public_media_url.startswith("https://"):
        raise RuntimeError("Facebook publishing needs a public HTTPS media URL.")
    r = requests.post(_base() + f"/{page}/photos",
        data={"url": public_media_url, "caption": post["caption"] + "\n\n" + post["hashtags"],
              "access_token": token}, timeout=60)
    r.raise_for_status()
    return str(r.json())

def publish_post(post):
    base = os.getenv("PUBLIC_MEDIA_BASE_URL", "").strip().rstrip("/")
    images = [p for p in (post.get("image_paths") or "").split("|") if p]
    if not images:
        raise RuntimeError("No generated/retrieved image is available to publish.")
    filename = os.path.basename(images[0])
    public_url = f"{base}/{filename}" if base else ""
    platform = post.get("platform", "Instagram")
    if platform == "Instagram":
        return publish_instagram(post, public_url)
    if platform == "Facebook":
        return publish_facebook(post, public_url)
    raise RuntimeError(f"Publishing to {platform} is not configured in this version.")
