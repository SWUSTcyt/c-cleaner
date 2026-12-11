"""C 盘可重下的包缓存 / 升级包 / 编辑器旧扩展。"""

import os
import re
from core.utils import get_dir_size, is_reparse

CATEGORY = "已知缓存"
MIN_SIZE = 10 * 1024 * 1024

# 扩展目录名：publisher.name-1.2.3 或 publisher.name-1.2.3-win32-x64
_EXT_DIR = re.compile(r"^(?P<ident>.+)-(?P<ver>\d+(?:\.\d+)+)(?:-[A-Za-z0-9_]+)*$")

# (相对用户主目录的路径, 说明)
SAFE_TARGETS = [
    (".cache/huggingface", "HuggingFace 缓存，可重新下载"),
    (".cache/torch", "PyTorch 缓存"),
    (".conda/pkgs", "Conda 包缓存"),
    ("AppData/Local/uv", "uv 包缓存"),
    ("AppData/Local/Yarn", "Yarn 缓存"),
    ("AppData/Local/npm", "npm 缓存"),
    ("AppData/Local/pip", "pip 缓存"),
    ("AppData/Roaming/LarkShell.exception_backup", "飞书异常备份"),
    ("AppData/Roaming/LarkShell/update", "飞书升级安装包，可重新下载"),
    ("AppData/Roaming/Tencent/WXWork/upgrade", "企业微信升级安装包"),
    ("AppData/Roaming/Cursor/CachedExtensionVSIXs", "Cursor 已下载的扩展安装包"),
    ("AppData/Local/Google/Chrome/User Data/OptGuideOnDeviceModel", "Chrome 本机模型，可重新下载"),
    ("AppData/Local/Google/Chrome/User Data/component_crx_cache", "Chrome 组件缓存"),
    ("AppData/Local/Microsoft/Edge/User Data/OptGuideOnDeviceModel", "Edge 本机模型，可重新下载"),
    ("AppData/Local/Ollama/updates", "Ollama 更新安装包残留"),
    ("AppData/Roaming/io.github.clash-verge-rev.clash-verge-rev/logs", "Clash 日志"),
]

# 同一扩展只留版本号最大的目录
EDITOR_EXT_DIRS = [
    (".cursor/extensions", "Cursor"),
    (".vscode/extensions", "VS Code"),
]


def _abs_path(home: str, rel: str) -> str:
    return os.path.join(home, rel.replace("/", os.sep))


def _version_key(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def _old_editor_extensions(home: str) -> list[dict]:
    """找出 Cursor / VS Code 的旧版扩展目录，保留同一扩展的最高版本。"""
    results = []
    for rel, editor in EDITOR_EXT_DIRS:
        root = _abs_path(home, rel)
        if not os.path.isdir(root):
            continue
        groups: dict[str, list[tuple[tuple[int, ...], str, str]]] = {}
        try:
            entries = os.scandir(root)
        except (PermissionError, OSError):
            continue
        with entries:
            for entry in entries:
                try:
                    if not entry.is_dir(follow_symlinks=False) or is_reparse(entry):
                        continue
                except OSError:
                    continue
                matched = _EXT_DIR.match(entry.name)
                if not matched:
                    continue
                groups.setdefault(matched.group("ident"), []).append(
                    (_version_key(matched.group("ver")), entry.path, entry.name)
                )
        for items in groups.values():
            if len(items) < 2:
                continue
            # 26.1209 和 26.51201 不是同一套版本号，混在一起比大小会留错目录
            widths = {tuple(len(str(part)) for part in ver) for ver, _path, _name in items}
            if len(widths) != 1:
                continue
            items.sort()
            newest = items[-1][0]
            keep_name = items[-1][2]
            for ver, path, _name in items:
                if ver >= newest:
                    continue
                try:
                    size = get_dir_size(path)
                except OSError:
                    continue
                if size < MIN_SIZE:
                    continue
                results.append({
                    "path": path,
                    "size": size,
                    "category": CATEGORY,
                    "reason": f"{editor} 旧版扩展，保留 {keep_name}",
                })
    return results


def scan() -> list[dict]:
    """扫描可安全清理的已知缓存目录。"""
    home = os.path.expanduser("~")
    results = []
    for rel, reason in SAFE_TARGETS:
        full = _abs_path(home, rel)
        if not os.path.exists(full):
            continue
        try:
            size = get_dir_size(full) if os.path.isdir(full) else os.path.getsize(full)
        except OSError:
            continue
        if size < MIN_SIZE:
            continue
        results.append({
            "path": full,
            "size": size,
            "category": CATEGORY,
            "reason": reason,
        })
    results.extend(_old_editor_extensions(home))
    results.sort(key=lambda x: x["size"], reverse=True)
    return results
