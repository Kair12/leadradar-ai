from urllib.parse import urlencode, urlsplit


def comment_link(comment, post, source):
    if (comment.meta or {}).get("demo") or (post.meta or {}).get("demo"):
        return ""
    url = comment.url or ""
    parsed = urlsplit(url)
    if parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password:
        return url
    # Older YouTube records predate the permalink column. Use their actual IDs.
    if source.platform == "YOUTUBE" and post.external_id and comment.external_id:
        return "https://www.youtube.com/watch?" + urlencode(
            {"v": post.external_id, "lc": comment.external_id}
        )
    return ""
