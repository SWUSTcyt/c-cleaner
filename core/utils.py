import os
import ctypes
import shutil
import stat


def format_size(size_bytes: int) -> str:
    """将字节数转换为人类可读的大小字符串"""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def is_admin() -> bool:
    """检查当前进程是否以管理员权限运行"""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _has_reparse_attribute(attrs: int) -> bool:
    return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def is_reparse(entry: os.DirEntry) -> bool:
    """联接、符号链接等重解析点。跟着走会把别的盘算进当前目录。"""
    try:
        return _has_reparse_attribute(entry.stat(follow_symlinks=False).st_file_attributes)
    except (AttributeError, OSError):
        return False


def is_reparse_path(path: str) -> bool:
    try:
        return _has_reparse_attribute(os.lstat(path).st_file_attributes)
    except (AttributeError, OSError):
        return False


def _clear_readonly(path: str):
    """去掉只读属性，避免 Windows 上 shutil/os.remove 直接失败。"""
    try:
        os.chmod(path, stat.S_IWRITE)
    except OSError:
        pass


def _rmtree_readonly(path: str):
    def _onerror(func, p, _exc):
        _clear_readonly(p)
        func(p)

    shutil.rmtree(path, onerror=_onerror)


def safe_delete(file_path: str) -> bool:
    """安全删除单个文件，跳过占用中或权限不足的文件，成功返回 True"""
    try:
        os.remove(file_path)
        return True
    except PermissionError:
        try:
            _clear_readonly(file_path)
            os.remove(file_path)
            return True
        except OSError:
            return False
    except OSError:
        return False


def safe_delete_dir(dir_path: str) -> bool:
    """安全删除目录，跳过占用中或权限不足的目录"""
    try:
        _rmtree_readonly(dir_path)
        return True
    except (PermissionError, OSError):
        return False


def get_dir_size(dir_path: str) -> int:
    """计算目录总大小（字节）。跳过无法访问的文件，不进入联接。"""
    if is_reparse_path(dir_path):
        return 0
    total = 0
    stack = [dir_path]
    while stack:
        current = stack.pop()
        try:
            entries = os.scandir(current)
        except (PermissionError, OSError):
            continue
        with entries:
            for entry in entries:
                try:
                    if is_reparse(entry):
                        continue
                    if entry.is_file(follow_symlinks=False):
                        total += entry.stat(follow_symlinks=False).st_size
                    elif entry.is_dir(follow_symlinks=False):
                        stack.append(entry.path)
                except (PermissionError, OSError):
                    continue
    return total


def scan_dir_files(dir_path: str, extensions: list[str] | None = None) -> list[str]:
    """递归扫描目录下的文件路径，可按扩展名过滤。不进入联接。"""
    if is_reparse_path(dir_path):
        return []
    files = []
    stack = [dir_path]
    while stack:
        current = stack.pop()
        try:
            entries = os.scandir(current)
        except (PermissionError, OSError):
            continue
        with entries:
            for entry in entries:
                try:
                    if is_reparse(entry):
                        continue
                    if entry.is_file(follow_symlinks=False):
                        if extensions is None or os.path.splitext(entry.name)[1].lower() in extensions:
                            files.append(entry.path)
                    elif entry.is_dir(follow_symlinks=False):
                        stack.append(entry.path)
                except (PermissionError, OSError):
                    continue
    return files
