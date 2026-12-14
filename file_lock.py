import os

try:
    import fcntl as _fcntl
except ImportError:
    _fcntl = None
    try:
        import msvcrt as _msvcrt
    except ImportError:
        _msvcrt = None

LOCK_EX = getattr(_fcntl, "LOCK_EX", 1)
LOCK_NB = getattr(_fcntl, "LOCK_NB", 2)
LOCK_UN = getattr(_fcntl, "LOCK_UN", 4)


def _fd(obj):
    return obj.fileno() if hasattr(obj, "fileno") else obj


def lock(obj, flags):
    if _fcntl is not None:
        op = 0
        if flags & LOCK_EX:
            op |= _fcntl.LOCK_EX
        if flags & LOCK_NB:
            op |= _fcntl.LOCK_NB
        if flags & LOCK_UN:
            op |= _fcntl.LOCK_UN
        _fcntl.flock(_fd(obj), op)
        return
    if _msvcrt is None:
        return
    fd = _fd(obj)
    pos = os.lseek(fd, 0, os.SEEK_CUR)
    os.lseek(fd, 0, os.SEEK_SET)
    try:
        if flags & LOCK_UN:
            _msvcrt.locking(fd, _msvcrt.LK_UNLCK, 1)
        elif flags & LOCK_NB:
            try:
                _msvcrt.locking(fd, _msvcrt.LK_NBLCK, 1)
            except OSError as e:
                raise BlockingIOError(e) from e
        else:
            _msvcrt.locking(fd, _msvcrt.LK_LOCK, 1)
    finally:
        try:
            os.lseek(fd, pos, os.SEEK_SET)
        except OSError:
            pass
