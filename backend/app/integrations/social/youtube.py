import asyncio
import re
from urllib.parse import urlencode
import httpx
from .base import SocialConnector, SocialPost, SocialComment


class YouTubeConnector(SocialConnector):
    def __init__(self, api_key):
        self.api_key = api_key

    async def request(self, resource, **params):
        async with httpx.AsyncClient(timeout=30) as client:
            for attempt in range(3):
                response = await client.get(
                    "https://www.googleapis.com/youtube/v3/" + resource,
                    params={**params, "key": self.api_key},
                )
                if response.status_code == 429 or response.status_code >= 500:
                    if attempt < 2:
                        await asyncio.sleep(2**attempt)
                        continue
                response.raise_for_status()
                return response.json()

    async def pages(self, resource, **params):
        token = None
        while True:
            data = await self.request(resource, **params, **({"pageToken": token} if token else {}))
            for item in data.get("items", []):
                yield item
            token = data.get("nextPageToken")
            if not token:
                return

    async def validate_source(self, source):
        return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}|UC[A-Za-z0-9_-]{22}", source.external_id))

    async def fetch_posts(self, source):
        video_ids = [source.external_id]
        if source.external_id.startswith("UC"):
            channel = await self.request("channels", part="contentDetails", id=source.external_id)
            items = channel.get("items", [])
            if not items:
                raise ValueError("Channel not found")
            playlist = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
            video_ids = []
            async for item in self.pages(
                "playlistItems", part="contentDetails", playlistId=playlist, maxResults=50
            ):
                video_ids.append(item["contentDetails"]["videoId"])
                if len(video_ids) >= 100:
                    break
        posts = []
        for start in range(0, len(video_ids), 50):
            data = await self.request(
                "videos", part="snippet", id=",".join(video_ids[start : start + 50])
            )
            for item in data.get("items", []):
                s = item["snippet"]
                posts.append(
                    SocialPost(
                        external_id=item["id"],
                        url="https://www.youtube.com/watch?v=" + item["id"],
                        title=s["title"],
                        content=s.get("description", ""),
                        author=s["channelTitle"],
                        published_at=s["publishedAt"],
                    )
                )
        return posts

    def normalize(self, item, video_id):
        s = item["snippet"]
        return SocialComment(
            external_id=item["id"],
            url="https://www.youtube.com/watch?" + urlencode({"v": video_id, "lc": item["id"]}),
            text=s.get("textOriginal", s.get("textDisplay", "")),
            author_name=s.get("authorDisplayName", ""),
            author_username=s.get("authorChannelId", {}).get("value", ""),
            author_profile_url=s.get("authorChannelUrl", ""),
            published_at=s["publishedAt"],
        )

    async def fetch_comments(self, post):
        comments = []
        async for thread in self.pages(
            "commentThreads",
            part="snippet",
            videoId=post.external_id,
            maxResults=100,
            textFormat="plainText",
        ):
            top = thread["snippet"]["topLevelComment"]
            comments.append(self.normalize(top, post.external_id))
            if thread["snippet"].get("totalReplyCount", 0):
                async for reply in self.pages(
                    "comments",
                    part="snippet",
                    parentId=top["id"],
                    maxResults=100,
                    textFormat="plainText",
                ):
                    comments.append(self.normalize(reply, post.external_id))
        return comments
