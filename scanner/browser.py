import os
from core.utils import get_dir_size, is_reparse


CATEGORY = "浏览器缓存"

# 这些目录删掉后浏览器会自己重建。Firefox 只碰 cache2，不删整个配置。
BROWSER_CACHE_DIRS = {
    "Chrome": [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "User Data", "Default", "Cache"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "User Data", "Default", "Code Cache"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "User Data", "Default", "GPUCache"),
    ],
    "Edge": [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Edge", "User Data", "Default", "Cache"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Edge", "User Data", "Default", "Code Cache"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Edge", "User Data", "Default", "GPUCache"),
    ],
    "Firefox": [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Mozilla", "Firefox", "Profiles"),
    ],
}


def _dir_item(path: str, reason: str) -> dict | None:
    size = get_dir_size(path)
    if size <= 0:
        return None
    return {
        "path": path,
        "size": size,
        "category": CATEGORY,
        "reason": reason,
    }


def _scan_firefox_profiles(base_dir: str) -> list[dict]:
    """只统计每个配置里的 cache2，不碰书签和登录数据。"""
    results = []
    if not os.path.isdir(base_dir):
        return results
    try:
        for profile in os.scandir(base_dir):
            try:
                if not profile.is_dir(follow_symlinks=False) or is_reparse(profile):
                    continue
            except OSError:
                continue
            cache_dir = os.path.join(profile.path, "cache2")
            item = _dir_item(cache_dir, f"Firefox 缓存 {profile.name}")
            if item:
                results.append(item)
    except (PermissionError, OSError):
        pass
    return results


def scan() -> list[dict]:
    """按缓存目录统计，避免把每个小文件都列成一条。"""
    results = []

    for browser_name, dirs in BROWSER_CACHE_DIRS.items():
        for cache_dir in dirs:
            if not cache_dir or not os.path.isdir(cache_dir):
                continue

            if browser_name == "Firefox":
                results.extend(_scan_firefox_profiles(cache_dir))
                continue
            item = _dir_item(cache_dir, f"{browser_name} 缓存")
            if item:
                results.append(item)

    return results
