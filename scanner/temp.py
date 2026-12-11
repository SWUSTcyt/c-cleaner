import os
from core.utils import get_dir_size


TEMP_DIRS = [
    os.environ.get("TEMP", ""),
    os.environ.get("TMP", ""),
    os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Temp"),
    os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "Prefetch"),
]

CATEGORY = "临时文件"


def scan() -> list[dict]:
    """按目录统计临时文件。TEMP 和 TMP 经常是同一个路径，只记一次。

    清理时清空目录内容、保留目录本身。
    """
    results = []
    seen: set[str] = set()
    for temp_dir in TEMP_DIRS:
        if not temp_dir or not os.path.isdir(temp_dir):
            continue
        key = os.path.normcase(os.path.abspath(temp_dir))
        if key in seen:
            continue
        seen.add(key)
        size = get_dir_size(temp_dir)
        if size <= 0:
            continue
        results.append({
            "path": temp_dir,
            "size": size,
            "category": CATEGORY,
            "wipe_contents": True,
            "reason": "临时目录，清空内容并保留目录",
        })
    return results
