import struct
import zlib
from typing import Dict, Any, List, Union
try:
    import numpy as np
    from numba import njit
    HAS_NUMBA = True
except ImportError:
    HAS_NUMBA = False

    def njit(*args, **kwargs):
        if len(args) == 1 and callable(args[0]) and (not kwargs):
            return args[0]

        def decorator(func):
            return func
        return decorator
TYPE_LIST_2D = 0
TYPE_LIST_1D = 1
TYPE_NDARRAY = 2
DTYPE_MAP = {'int8': 1, 'int16': 2, 'int32': 3, 'int64': 4, 'uint8': 5, 'uint16': 6, 'uint32': 7, 'uint64': 8, 'float32': 9, 'float64': 10}
REV_DTYPE_MAP = {v: k for k, v in DTYPE_MAP.items()}
if HAS_NUMBA:

    @njit
    def rle_encode_loop(flat_grid):
        n = len(flat_grid)
        lengths = np.zeros(n, dtype=np.uint16)
        values = np.zeros(n, dtype=np.uint16)
        if n == 0:
            return (lengths[:0], values[:0])
        run_idx = 0
        current_val = flat_grid[0]
        current_len = 1
        for i in range(1, n):
            val = flat_grid[i]
            if val == current_val:
                current_len += 1
                if current_len == 65535:
                    lengths[run_idx] = current_len
                    values[run_idx] = current_val
                    run_idx += 1
                    current_len = 0
            else:
                if current_len > 0:
                    lengths[run_idx] = current_len
                    values[run_idx] = current_val
                    run_idx += 1
                current_val = val
                current_len = 1
        if current_len > 0:
            lengths[run_idx] = current_len
            values[run_idx] = current_val
            run_idx += 1
        return (lengths[:run_idx], values[:run_idx])

    @njit
    def rle_decode_loop(lengths, values):
        total_len = 0
        for i in range(len(lengths)):
            total_len += lengths[i]
        out = np.zeros(total_len, dtype=np.uint16)
        idx = 0
        for i in range(len(lengths)):
            l = lengths[i]
            v = values[i]
            out[idx:idx + l] = v
            idx += l
        return out
else:

    def rle_encode_loop(flat_grid):
        n = len(flat_grid)
        if n == 0:
            return ([], [])
        lengths = []
        values = []
        current_val = flat_grid[0]
        current_len = 1
        for i in range(1, n):
            val = flat_grid[i]
            if val == current_val:
                current_len += 1
                if current_len == 65535:
                    lengths.append(current_len)
                    values.append(current_val)
                    current_len = 0
            else:
                if current_len > 0:
                    lengths.append(current_len)
                    values.append(current_val)
                current_val = val
                current_len = 1
        if current_len > 0:
            lengths.append(current_len)
            values.append(current_val)
        return (lengths, values)

def get_type_and_dtype_code(grid):
    if grid is None:
        return (0, 0)
    if hasattr(grid, 'shape') and hasattr(grid, 'dtype'):
        return (TYPE_NDARRAY, DTYPE_MAP.get(str(grid.dtype), 0))
    elif len(grid) > 0 and isinstance(grid[0], (list, tuple)):
        return (TYPE_LIST_2D, 0)
    else:
        return (TYPE_LIST_1D, 0)

def compress_tiles_rle(tile_grid) -> bytes:
    if tile_grid is None:
        return b''
    if hasattr(tile_grid, 'tolist'):
        flat_grid = tile_grid.flatten()
    elif len(tile_grid) > 0 and isinstance(tile_grid[0], (list, tuple)):
        flat_grid = [x for row in tile_grid for x in row]
    else:
        flat_grid = list(tile_grid)
    if HAS_NUMBA:
        arr = np.array(flat_grid, dtype=np.uint16)
        lengths, values = rle_encode_loop(arr)
        rle_payload = np.column_stack((lengths.astype(np.uint16), values.astype(np.uint16)))
        return rle_payload.tobytes()
    else:
        lengths, values = rle_encode_loop(flat_grid)
        payload = bytearray()
        for l, v in zip(lengths, values):
            v_uint16 = int(v) & 65535
            payload.extend(struct.pack('<HH', l, v_uint16))
        return bytes(payload)

def serialize_grid(grid) -> bytes:
    if grid is None:
        return struct.pack('<B', 0)

    def get_shape_and_flat(lst):
        if not isinstance(lst, (list, tuple)):
            if hasattr(lst, 'tolist'):
                lst = lst.tolist()
            else:
                try:
                    lst = list(lst)
                except TypeError:
                    return ((), [float(lst)])
        if not lst:
            return ((0,), [])
        if isinstance(lst[0], (list, tuple)) or hasattr(lst[0], '__len__'):
            sub_shapes = []
            all_flats = []
            for x in lst:
                sh, fl = get_shape_and_flat(x)
                sub_shapes.append(sh)
                all_flats.extend(fl)
            first_shape = sub_shapes[0]
            return ((len(lst),) + first_shape, all_flats)
        else:
            return ((len(lst),), [float(x) for x in lst])
    try:
        shape, flat = get_shape_and_flat(grid)
    except Exception:
        return struct.pack('<B', 1)
    if len(shape) == 0 or (len(shape) == 1 and shape[0] == 0):
        return struct.pack('<B', 1)
    num_dims = len(shape)
    dims_bytes = struct.pack(f'<{num_dims}I', *shape)
    values_bytes = struct.pack(f'<{len(flat)}d', *flat)
    return struct.pack('<BB', 4, num_dims) + dims_bytes + values_bytes

def deserialize_grid(data: bytes, offset: int) -> tuple[Union[None, List], int]:
    if offset >= len(data):
        raise ValueError('Deserialization offset out of bounds')
    flag = data[offset]
    offset += 1
    if flag == 0:
        return (None, offset)
    elif flag == 1:
        return ([], offset)
    elif flag == 4:
        if offset >= len(data):
            raise ValueError('State payload malformed: missing dimensions info')
        num_dims = data[offset]
        offset += 1
        if offset + num_dims * 4 > len(data):
            raise ValueError('State payload malformed: dimensions data out of bounds')
        shape = struct.unpack_from(f'<{num_dims}I', data, offset)
        offset += num_dims * 4
        total_elements = 1
        for dim in shape:
            total_elements *= dim
        if offset + total_elements * 8 > len(data):
            raise ValueError('State payload malformed: grid values out of bounds')
        flat = struct.unpack_from(f'<{total_elements}d', data, offset)
        offset += total_elements * 8

        def reconstruct(flat_list, shape_tuple):
            if len(shape_tuple) == 1:
                return list(flat_list)
            dim = shape_tuple[0]
            sub_shape = shape_tuple[1:]
            sub_size = 1
            for d in sub_shape:
                sub_size *= d
            res = []
            for i in range(dim):
                sub_flat = flat_list[i * sub_size:(i + 1) * sub_size]
                res.append(reconstruct(sub_flat, sub_shape))
            return res
        grid = reconstruct(flat, shape)
        return (grid, offset)
    else:
        raise ValueError(f'Unknown grid flag: {flag}')

def restore_tile_grid(flat_grid: List[int], dtype_str: str, tile_type: int):
    if dtype_str.startswith('int'):
        flat_grid = [v - 65536 if v >= 32768 else v for v in flat_grid]
    if tile_type == TYPE_NDARRAY:
        try:
            import numpy as np
            arr = np.array(flat_grid)
            arr = arr.astype(dtype_str)
            return arr.reshape((32, 32))
        except (ImportError, NameError):
            pass
    if tile_type == TYPE_LIST_1D:
        return flat_grid
    else:
        return [flat_grid[i * 32:(i + 1) * 32] for i in range(32)]

def to_array_if_needed(grid, type_code, dtype_code):
    if grid is None:
        return None
    if type_code == TYPE_NDARRAY:
        try:
            import numpy as np
            dtype_str = REV_DTYPE_MAP.get(dtype_code, 'float64')
            return np.array(grid, dtype=dtype_str)
        except (ImportError, NameError):
            return grid
    return grid

def serialize_chunk(chunk_data: Dict[str, Any]) -> bytes:
    chunk_x = chunk_data.get('chunk_x', 0)
    chunk_y = chunk_data.get('chunk_y', 0)
    tile_grid = chunk_data.get('tile_grid')
    temp_grid = chunk_data.get('temp_grid')
    gas_grid = chunk_data.get('gas_grid')
    tile_type, tile_dtype_code = get_type_and_dtype_code(tile_grid)
    temp_type, temp_dtype_code = get_type_and_dtype_code(temp_grid)
    gas_type, gas_dtype_code = get_type_and_dtype_code(gas_grid)
    tile_rle_bytes = compress_tiles_rle(tile_grid)
    rle_len = len(tile_rle_bytes)
    metadata_bytes = struct.pack('<BBBBBB', tile_type, tile_dtype_code, temp_type, temp_dtype_code, gas_type, gas_dtype_code)
    temp_bytes = serialize_grid(temp_grid)
    gas_bytes = serialize_grid(gas_grid)
    state_payload = metadata_bytes + temp_bytes + gas_bytes
    state_zlib_bytes = zlib.compress(state_payload)
    header = struct.pack('<7siiI', b'DRZLT02', chunk_x, chunk_y, rle_len)
    return header + tile_rle_bytes + state_zlib_bytes

def deserialize_chunk(binary_data: bytes) -> Dict[str, Any]:
    if len(binary_data) < 19:
        raise ValueError(f'Binary data too short: expected at least 19 bytes, got {len(binary_data)} bytes')
    magic, chunk_x, chunk_y, rle_len = struct.unpack('<7siiI', binary_data[:19])
    if magic != b'DRZLT02':
        raise ValueError(f"Invalid MagicID: expected 'DRZLT02', got '{magic.decode(errors='replace')}'")
    if 19 + rle_len > len(binary_data):
        raise ValueError(f'RLE block length {rle_len} exceeds remaining binary data of size {len(binary_data) - 19}')
    tile_rle_bytes = binary_data[19:19 + rle_len]
    state_zlib_bytes = binary_data[19 + rle_len:]
    try:
        state_payload = zlib.decompress(state_zlib_bytes)
    except zlib.error as e:
        raise ValueError(f'Failed to decompress StateZlib: {e}')
    if len(state_payload) < 6:
        raise ValueError('Decompressed state payload is too short to contain metadata header')
    tile_type, tile_dtype_code, temp_type, temp_dtype_code, gas_type, gas_dtype_code = struct.unpack('<BBBBBB', state_payload[:6])
    temp_grid, offset = deserialize_grid(state_payload, 6)
    gas_grid, offset = deserialize_grid(state_payload, offset)
    if len(tile_rle_bytes) % 4 != 0:
        raise ValueError(f'TileRLE bytes length must be a multiple of 4, got {len(tile_rle_bytes)}')
    if HAS_NUMBA:
        rle_arr = np.frombuffer(tile_rle_bytes, dtype=np.uint16).reshape(-1, 2)
        lengths = rle_arr[:, 0]
        values = rle_arr[:, 1]
        flat_tile_grid = rle_decode_loop(lengths, values)
    else:
        num_runs = len(tile_rle_bytes) // 4
        flat_tile_grid = []
        for i in range(num_runs):
            l, v = struct.unpack_from('<HH', tile_rle_bytes, i * 4)
            flat_tile_grid.extend([v] * l)
    if len(flat_tile_grid) != 1024:
        raise ValueError(f'Decoded tile grid size must be 1024 for a 32x32 chunk, got {len(flat_tile_grid)}')
    tile_dtype_str = REV_DTYPE_MAP.get(tile_dtype_code, 'int32')
    tile_grid = restore_tile_grid(flat_tile_grid, tile_dtype_str, tile_type)
    temp_grid = to_array_if_needed(temp_grid, temp_type, temp_dtype_code)
    gas_grid = to_array_if_needed(gas_grid, gas_type, gas_dtype_code)
    return {'chunk_x': chunk_x, 'chunk_y': chunk_y, 'tile_grid': tile_grid, 'temp_grid': temp_grid, 'gas_grid': gas_grid}