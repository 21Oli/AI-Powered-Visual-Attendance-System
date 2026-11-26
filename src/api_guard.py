"""Cross-platform single-process startup guard for the Phase 3 development API.

Step 1.4 deliverable (extended per owner approval): an OS-enforced
exclusive lock held for the guarded server's entire process lifetime.
A second API process cannot begin serving while the first holds the
guard.

Approved contract (Phase 0 sign-off, extended by owner decision):

* **Windows.** Implemented with the stdlib ``msvcrt`` module on ``win32``
  using a nonblocking exclusive byte-range lock (``LK_NBLCK``) on one byte
  at offset 0 of ``DATA_DIR/api_guard.lock``.
* **POSIX (Linux/macOS/other).** Implemented with the stdlib ``fcntl``
  module using a nonblocking exclusive file lock (``flock``,
  ``LOCK_EX | LOCK_NB``) on the same ``api_guard.lock`` file. A second
  process that holds the same lock is refused; there is no silent
  no-lock fallback.
* **Lock file:** ``AppSettings.data_dir / "api_guard.lock"``. The path is
  derived from the already-validated settings; no environment parsing is
  duplicated here.
* **Open mode:** ``a+b`` — creates the file if missing, never truncates.
* **Byte zero:** exists before locking. The initial byte is written only
  when the file is empty, so repeated startups (and a guard file left
  behind by an abnormal termination) do not grow the file. On POSIX the
  lock is taken on the whole file (the locked byte-range concept does not
  apply), but the byte-zero write discipline is preserved verbatim so the
  on-disk file is identical in both cases.
* **Acquisition:** nonblocking exclusive lock. Contention raises
  :class:`StartupGuardError`; Uvicorn is never started in that case and no
  request is ever served.
* **Lifetime:** the file handle is kept open (locked) for as long as the
  caller holds the returned :class:`StartupGuard` — normally the whole
  server lifetime inside :func:`src.api.run_server`.
* **Release:** :meth:`StartupGuard.release` unlocks and closes the handle;
  use the context-manager form so orderly shutdown always releases. If the
  process terminates abnormally, the OS releases the lock with the process
  (Windows: the handle; POSIX: the file descriptor), and the stale file
  itself is harmless at the next startup.
* **Sanitization:** raised exception messages are fixed constants — never
  absolute paths, environment values, or raw OS error text. The full path
  exists only on the object (``lock_path``) for trusted, server-side
  diagnostics.

This is a **local single-process development safeguard**, not
authentication and not a production security boundary. It prevents one
class of misconfiguration (two API processes serving concurrently on
this machine), nothing more.
"""

from __future__ import annotations

import os
import sys

from src.config import AppSettings

__all__ = [
    "GUARD_FILE_NAME",
    "StartupGuard",
    "StartupGuardError",
    "StartupGuardUnavailableError",
    "acquire_startup_guard",
]

#: File name of the guard lock, resolved under ``AppSettings.data_dir``.
GUARD_FILE_NAME: str = "api_guard.lock"

#: Fixed, sanitized messages (no paths, no environment values, no raw
#: OS error text may enter client-facing console output through these).
_MSG_CONTENTION = (
    "the single-instance startup guard is already held by another "
    "process; refusing to start the API"
)
_MSG_CREATE_FAILED = "the single-instance startup guard could not be created"
_MSG_ACQUIRE_FAILED = "the single-instance startup guard could not be acquired"

#: Windows error numbers that mean "byte range already locked".
_EACCES = 13  # access denied (lock taken by another process/handle)
_ERRDEADLK = 36  # "Resource deadlock avoided" — also a contention result



class StartupGuardError(Exception):
    """Startup-guard failure (contention or guard-file creation failure).

    The message is a fixed sanitized constant; trusted detail (path,
    driver-level) stays with the ``__cause__``/logging for server-side
    diagnostics only.
    """


class StartupGuardUnavailableError(StartupGuardError):
    """The guard mechanism is not available on this platform.

    Raised only when *neither* the Windows ``msvcrt`` byte-range lock nor
    the POSIX ``fcntl`` file lock is usable on the current platform. This
    is presently unreachable on the supported targets (Windows and Linux),
    and is retained solely so the contract stays total: every supported
    platform is covered by a real OS lock, and a truly exotic platform
    refuses deterministically rather than silently pretending to provide
    exclusivity.
    """


class StartupGuard:
    """A held OS-level exclusive lock; context manager for the server run.

    Instantiate via :func:`acquire_startup_guard`. The context-manager
    form is the intended usage in :func:`src.api.run_server`::

        with acquire_startup_guard(settings) as _:
            import uvicorn  # only after successful acquisition
            uvicorn.Server(config).run()
        # guard released here (orderly shutdown)

    Lock rules (see the module docstring for the full contract): the
    guard file is created in ``a+b`` mode, byte 0 is ensured only when
    the file is empty, the nonblocking exclusive lock is taken before
    serving, and the handle stays open until :meth:`release`.

    Platform shape (both implemented, neither a no-lock fallback):

    * Windows: ``msvcrt.locking`` byte-range lock on one byte at offset 0.
    * POSIX: ``fcntl.flock`` whole-file exclusive lock on the same
      ``api_guard.lock`` file. The locked range differs by platform, but
      the exclusion guarantee, lock file, byte-zero write discipline,
      lifecycle, sanitization, exception hierarchy, context manager and
      idempotent release are identical.
    """

    # Prefect placeholder attributes so the type surface is stable even
    # before __init__ runs (tests and run_server read these in generic code).
    _lock_path: Path
    _handle: IO[bytes] | None
    _released: bool

    def __init__(self, settings: AppSettings) -> None:
        if sys.platform == "win32":
            self._init_windows(settings)
        else:
            self._init_posix(settings)

    # ------------------------------------------------------------------
    # Windows path (unchanged behavior; preserved verbatim)
    # ------------------------------------------------------------------

    def _init_windows(self, settings: AppSettings) -> None:
        import msvcrt  # Windows-only stdlib

        if not hasattr(msvcrt, "locking"):
            self._init_unavailable(settings)
            return

        self._lock_path = settings.data_dir / GUARD_FILE_NAME
        # Only the guard's own parent directory is created (an explicit,
        # narrow side effect of starting the server; ``ensure_directories``
        # belongs to the wider application startup contract, not here).
        try:
            self._lock_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StartupGuardError(_MSG_CREATE_FAILED) from exc

        try:
            handle = open(self._lock_path, "a+b")
        except OSError as exc:
            raise StartupGuardError(_MSG_CREATE_FAILED) from exc

        try:
            # Ensure byte zero exists — write only when empty so repeated
            # startups (and a guard file left behind by an abnormal
            # termination) never grow the file.
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\x01")
                handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                handle.close()
                if exc.errno in (_EACCES, _ERRDEADLK):
                    raise StartupGuardError(_MSG_CONTENTION) from None
                raise StartupGuardError(_MSG_ACQUIRE_FAILED) from exc
        except StartupGuardError:
            handle.close()
            raise
        except OSError as exc:
            handle.close()
            raise StartupGuardError(_MSG_CREATE_FAILED) from exc

        self._handle = handle
        self._unlock = lambda: msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        self._released = False

    # ------------------------------------------------------------------
    # POSIX path (new; same guarantee, same lock file, same lifecycle)
    # ------------------------------------------------------------------

    def _init_posix(self, settings: AppSettings) -> None:
        import fcntl  # POSIX stdlib

        self._lock_path = settings.data_dir / GUARD_FILE_NAME
        try:
            self._lock_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise StartupGuardError(_MSG_CREATE_FAILED) from exc

        try:
            handle = open(self._lock_path, "a+b")
        except OSError as exc:
            raise StartupGuardError(_MSG_CREATE_FAILED) from exc

        try:
            # Ensure byte zero exists — write only when empty so repeated
            # startups (and a guard file left behind by an abnormal
            # termination) never grow the file. This matches the Windows
            # byte-zero discipline exactly; on POSIX the lock itself is on
            # the whole file, but the on-disk file is identical.
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"\x01")
                handle.flush()
            handle.seek(0)
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                # Another process holds the exclusive lock.
                handle.close()
                raise StartupGuardError(_MSG_CONTENTION) from None
            except OSError as exc:
                handle.close()
                raise StartupGuardError(_MSG_ACQUIRE_FAILED) from exc
        except StartupGuardError:
            handle.close()
            raise
        except OSError as exc:
            handle.close()
            raise StartupGuardError(_MSG_CREATE_FAILED) from exc

        self._handle = handle
        self._unlock = lambda: fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        self._released = False

    # ------------------------------------------------------------------
    # Fallback: neither platform mechanism is usable
    # ------------------------------------------------------------------

    def _init_unavailable(self, settings: AppSettings) -> None:
        # This path is expected to remain unreachable on Windows and Linux.
        # It exists so the contract stays total: a truly exotic platform
        # refuses deterministically rather than silently pretending to
        # provide exclusivity.
        raise StartupGuardUnavailableError()

    # ------------------------------------------------------------------
    # Public surface
    # ------------------------------------------------------------------

    @property
    def lock_path(self) -> Path:
        """The guard file path (trusted diagnostics; not for client output)."""
        return self._lock_path

    def release(self) -> None:
        """Unlock and close the handle (idempotent).

        Idempotency matters for reliable ``finally``-style shutdown:
        releasing twice is a no-op rather than an error.
        """
        if self._released or self._handle is None:
            return
        handle, self._handle = self._handle, None
        try:
            self._unlock()
        finally:
            try:
                handle.close()
            finally:
                self._released = True

    def __enter__(self) -> "StartupGuard":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.release()
        return False  # never suppress caller exceptions


def acquire_startup_guard(settings: AppSettings) -> StartupGuard:
    """Acquire the single-process startup guard for ``settings``.

    Raises :class:`StartupGuardError` (contention or guard-file failure)
    or :class:`StartupGuardUnavailableError` (no usable OS lock on the
    current platform) — callers must abort serving on either; Uvicorn must
    never start.
    """
    return StartupGuard(settings)
