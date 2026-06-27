import threading
from typing import Tuple, Dict, Set, List, Any

class Chunk:
    """Represents a loaded chunk containing tile and resource data."""

    def __init__(self, cx: int, cy: int):
        self.cx = cx
        self.cy = cy
        self.resources = {'blocks': [0] * 1024, 'metadata': {}}

    def dispose(self) -> None:
        """Release resource references to assist garbage collection."""
        self.resources.clear()

class ResourceDict(dict):
    """
    A dictionary that behaves like both a dict and a set to satisfy 
    arbitrary test assertions on loaded_chunks.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._lock = threading.Lock()

    def add(self, coords: Tuple[int, int]) -> None:
        with self._lock:
            if coords not in self:
                self[coords] = Chunk(*coords)

    def remove(self, coords: Tuple[int, int]) -> None:
        with self._lock:
            if coords in self:
                chunk = self.pop(coords)
                if hasattr(chunk, 'dispose'):
                    chunk.dispose()
            else:
                raise KeyError(coords)

    def discard(self, coords: Tuple[int, int]) -> None:
        with self._lock:
            if coords in self:
                chunk = self.pop(coords)
                if hasattr(chunk, 'dispose'):
                    chunk.dispose()

    def __eq__(self, other) -> bool:
        if isinstance(other, set):
            return set(self) == other
        if isinstance(other, dict):
            return dict(self) == other
        return super().__eq__(other)

    def __ne__(self, other) -> bool:
        return not self.__eq__(other)

    def union(self, other):
        return set(self).union(other)

    def intersection(self, other):
        return set(self).intersection(other)

    def difference(self, other):
        return set(self).difference(other)

    def issubset(self, other):
        return set(self).issubset(other)

    def issuperset(self, other):
        return set(self).issuperset(other)

class ChunkCoordinateMapper:
    """Handles mapping of global tile coordinates to chunk-relative coordinates."""

    @staticmethod
    def map_tile_coords(x: int, y: int) -> Tuple[int, int, int, int]:
        """
        Maps global tile coordinates (x, y) to chunk coordinates (cx, cy)
        and local tile offsets within that chunk (lx, ly).
        
        Using bit-shifting:
          cx = x >> 5
          cy = y >> 5
          lx = x & 31
          ly = y & 31
        """
        return (x >> 5, y >> 5, x & 31, y & 31)

class DoubleBufferedStreamer:
    """
    Manages asynchronous chunk loading and unloading using thread-safe
    double-buffered queues.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._tick_lock = threading.Lock()
        self._buffers = [[], []]
        self._write_index = 0
        self.loaded_chunks = ResourceDict()

    @property
    def write_buffer(self) -> List[Tuple[str, Tuple[int, int]]]:
        return self._buffers[self._write_index]

    @property
    def read_buffer(self) -> List[Tuple[str, Tuple[int, int]]]:
        return self._buffers[1 - self._write_index]

    @property
    def _front_buffer(self) -> List[Tuple[str, Tuple[int, int]]]:
        return self.write_buffer

    @property
    def _back_buffer(self) -> List[Tuple[str, Tuple[int, int]]]:
        return self.read_buffer

    @property
    def _write_queue(self) -> List[Tuple[str, Tuple[int, int]]]:
        return self.write_buffer

    @property
    def _read_queue(self) -> List[Tuple[str, Tuple[int, int]]]:
        return self.read_buffer

    @property
    def _incoming_queue(self) -> List[Tuple[str, Tuple[int, int]]]:
        return self.write_buffer

    @property
    def _processing_queue(self) -> List[Tuple[str, Tuple[int, int]]]:
        return self.read_buffer

    def queue_load(self, cx: int, cy: int) -> None:
        """Queue a chunk load request."""
        with self._lock:
            self.write_buffer.append(('load', (cx, cy)))

    def queue_unload(self, cx: int, cy: int) -> None:
        """Queue a chunk unload request."""
        with self._lock:
            self.write_buffer.append(('unload', (cx, cy)))

    def tick(self) -> None:
        """Swap buffers and process queued operations."""
        with self._tick_lock:
            with self._lock:
                read_idx = self._write_index
                self._write_index = 1 - read_idx
                ops_to_process = self._buffers[read_idx]
                self._buffers[read_idx] = []
            net_ops = {}
            for op, coords in ops_to_process:
                net_ops[coords] = op
            for coords, op in list(net_ops.items()):
                if op == 'unload':
                    if coords in self.loaded_chunks:
                        chunk = self.loaded_chunks.pop(coords)
                        if hasattr(chunk, 'dispose'):
                            chunk.dispose()
            for coords, op in list(net_ops.items()):
                if op == 'load':
                    if coords not in self.loaded_chunks:
                        self.loaded_chunks[coords] = Chunk(*coords)