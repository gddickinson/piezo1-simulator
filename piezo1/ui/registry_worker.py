"""One registry analysis, off the GUI thread.

Several of these take tens of seconds — the family comparison 51 s, Liu 2025
32 s, the variant survey 10 s on this machine — and they ran inline, so the
window stopped repainting and macOS offered to force-quit it. A frozen window
during a scientific calculation is indistinguishable from a crashed one.

The same shape as :class:`piezo1.ui.analysis_controller.AnalysisWorker`: a
``QObject`` moved onto a ``QThread``, its result delivered by signal. What is
added here is the *stamp*: the structure the run started on travels with it,
and a result that comes back after the entry has changed is dropped rather
than shown under the new entry's name.
"""

from __future__ import annotations

from PyQt6.QtCore import QObject, QThread, pyqtSignal
from .stay_awake import hold as _stay_awake, release as _let_sleep

__all__ = ["RegistryWorker", "RegistryRunner"]


class RegistryWorker(QObject):
    """Calls one analysis and emits what it returned."""

    finished = pyqtSignal(str, object)
    failed = pyqtSignal(str, str)

    def __init__(self, key: str, call) -> None:
        super().__init__()
        self.key = key
        self._call = call

    def run(self) -> None:
        try:
            self.finished.emit(self.key, self._call())
        except Exception as exc:                  # reported in the status bar
            self.failed.emit(self.key, f"{type(exc).__name__}: {exc}")


class RegistryRunner:
    """Runs one analysis at a time for a window, and reports to it."""

    def __init__(self, window) -> None:
        self.win = window
        self._thread: QThread | None = None
        self._worker: RegistryWorker | None = None
        self.key = ""
        self._title = ""
        self._structure = None
        self._waiting: list[tuple] = []

    @property
    def busy(self) -> bool:
        return self._thread is not None

    def start(self, key: str, title: str, call, on_done) -> bool:
        """Begin ``call`` in a worker, or as soon as the one running is done.

        Asked for while another ran, a report used to be dropped with a line
        about the other one, and nothing ever opened.
        """
        if self._thread is not None:
            if key == self.key or any(key == k for k, *_ in self._waiting):
                self.win._set_status(f"{title}: already on its way")
            else:
                self._waiting.append((key, title, call, on_done))
                self.win._set_status(
                    f"{title}: runs next, when “{self._title}” is done")
            return True
        self.key, self._title, self._on_done = key, title, on_done
        self._structure = self.win.structure
        self.win._set_status(f"running {key} — the window stays usable…")
        self._thread = QThread()
        self._worker = RegistryWorker(key, call)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._finished)
        self._worker.failed.connect(self._failed)
        _stay_awake(self)             # macOS naps a covered window
        self._thread.start()
        return True

    def cleanup(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
        self._thread = None
        self._worker = None
        self.key = ""
        _let_sleep(self)

    def _failed(self, key: str, message: str) -> None:
        self.cleanup()
        self.win._set_status(f"{key} did not run: {message}")
        self._next()

    def _finished(self, key: str, data) -> None:
        stale = self._structure is not self.win.structure
        title, on_done = self._title, self._on_done
        self.cleanup()
        if stale:
            self.win._set_status(
                f"discarded the {key} result: the entry changed while it ran")
        else:
            on_done(key, title, data)
        self._next()

    def _next(self) -> None:
        if self._waiting and self._thread is None:
            self.start(*self._waiting.pop(0))
