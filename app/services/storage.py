"""Private Supabase Storage helpers for durable per-user project assets."""
import json
import urllib.error
import urllib.parse
import urllib.request

BUCKET = "comedy-media"


class StorageError(RuntimeError):
    pass


def _url(base_url: str, object_path: str) -> str:
    encoded = "/".join(urllib.parse.quote(part, safe="") for part in object_path.strip("/").split("/"))
    return f"{base_url.rstrip('/')}/storage/v1/object/{BUCKET}/{encoded}"


def upload_object(base_url: str, anon_key: str, access_token: str,
                  object_path: str, content: bytes, content_type: str) -> str:
    if not base_url or not anon_key or not access_token:
        raise StorageError("Supabase Storage configuration/session missing.")
    request = urllib.request.Request(
        _url(base_url, object_path), data=content, method="POST",
        headers={
            "apikey": anon_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": content_type or "application/octet-stream",
            "x-upsert": "true",
            "cache-control": "3600",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            response.read()
        return object_path
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise StorageError(f"Supabase Storage upload failed ({exc.code}): {detail[:500]}")


def download_object(base_url: str, anon_key: str, access_token: str,
                    object_path: str) -> bytes:
    if not base_url or not anon_key or not access_token:
        raise StorageError("Supabase Storage configuration/session missing.")
    request = urllib.request.Request(
        _url(base_url, object_path), method="GET",
        headers={"apikey": anon_key, "Authorization": f"Bearer {access_token}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise StorageError(f"Supabase Storage download failed ({exc.code}): {detail[:500]}")
