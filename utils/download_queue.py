"""Очередь блокирующих операций Telegram, независимая от приема обновлений."""

import threading
from collections import OrderedDict
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial


class DownloadQueueFull(Exception):
    """Все воркеры и места ожидания заняты."""


class DownloadQueue:
    """FIFO с немедленным удалением отмененных заявок по их Future."""

    def __init__(self, workers: int, max_waiting: int):
        self._pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="nuvio-download")
        self._workers = workers
        self._max_waiting = max_waiting
        self._lock = threading.Lock()
        self._running = 0
        self._closed = False
        self._waiting: OrderedDict[Future, Callable] = OrderedDict()

    @property
    def waiting(self) -> int:
        with self._lock:
            return len(self._waiting)

    def submit(self, func: Callable, *args) -> Future:
        future = Future()
        job = partial(func, *args)
        with self._lock:
            if self._closed:
                raise RuntimeError("Очередь загрузок остановлена")
            if self._running < self._workers:
                self._pool.submit(self._run, future, job)
                self._running += 1
            elif len(self._waiting) < self._max_waiting:
                self._waiting[future] = job
                future.add_done_callback(self._remove_cancelled)
            else:
                raise DownloadQueueFull
        return future

    def _remove_cancelled(self, future: Future) -> None:
        if future.cancelled():
            with self._lock:
                self._waiting.pop(future, None)

    def _run(self, future: Future, job: Callable) -> None:
        while True:
            # Отмена могла прийти между извлечением из очереди и началом работы.
            if future.set_running_or_notify_cancel():
                try:
                    result = job()
                except BaseException as exc:
                    # Включает CancelledByUser. Исключение получает ожидающий хендлер.
                    future.set_exception(exc)
                else:
                    future.set_result(result)
                    del result
            with self._lock:
                if not self._waiting:
                    self._running -= 1
                    return
                future, job = self._waiting.popitem(last=False)

    def shutdown(self) -> None:
        """Дожидается принятых задач после остановки приема обновлений."""
        with self._lock:
            self._closed = True
        self._pool.shutdown(wait=True)
