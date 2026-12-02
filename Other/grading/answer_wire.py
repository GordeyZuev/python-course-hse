"""Bounded JSON messages for the Pandas homework. Only explicit data types cross."""
from collections.abc import Iterator
import datetime
import decimal
import json
import math
import re

import numpy as np
import pandas as pd


MAX_MESSAGE = 2 * 1024 * 1024
PLAIN_DTYPES = {
    'object', 'str', 'string', 'bool', 'boolean',
    *(f'{kind}{bits}' for kind in ('Int', 'UInt', 'int', 'uint') for bits in (8, 16, 32, 64)),
    'float16', 'float32', 'float64', 'Float32', 'Float64',
}


class ProtocolError(RuntimeError):
    pass


def vector(values):
    dtype = str(values.dtype)
    items = [pack(item) for item in values]
    if isinstance(values.dtype, pd.CategoricalDtype):
        return ['categorical', items, pack(values.dtype.categories), values.dtype.ordered]
    if pd.api.types.is_datetime64_any_dtype(values.dtype):
        # Timestamps carry their offset. In particular a nonzero offset must
        # survive transport so the UTC assertion can distinguish it.
        return ['datetime', items, isinstance(values.dtype, pd.DatetimeTZDtype)]
    return [dtype if dtype in PLAIN_DTYPES else 'object', items]


def unvector(payload):
    kind, items, *extra = payload
    if not isinstance(items, list):
        raise ProtocolError('Expected column values')
    values = [unpack(item) for item in items]
    if kind == 'categorical':
        return pd.Categorical(values, categories=unpack(extra[0]), ordered=extra[1])
    if kind == 'datetime':
        if any(v is not pd.NaT and not isinstance(v, pd.Timestamp) for v in values):
            raise ProtocolError('Expected timestamps')
        if extra == [True] and all(v is pd.NaT for v in values):
            return pd.array(values, dtype='datetime64[ns, UTC]')
        return pd.DatetimeIndex(values).array
    if kind not in PLAIN_DTYPES or extra:
        raise ProtocolError('Unsupported column type')
    return pd.array(values, dtype=kind)


def pack(value):
    if isinstance(value, pd.DataFrame):
        return ['frame', pack(value.index), pack(value.columns),
                [vector(col) for _, col in value.items()]]
    if isinstance(value, pd.Series):
        return ['series', pack(value.index), pack(value.name), vector(value)]
    if isinstance(value, pd.MultiIndex):
        return ['multi', [pack(value.get_level_values(i)) for i in range(value.nlevels)]]
    if isinstance(value, pd.RangeIndex):
        return ['range', value.start, value.stop, value.step, pack(value.name)]
    if isinstance(value, pd.Index):
        return ['index', pack(value.name), vector(value)]
    if value is pd.NA or value is pd.NaT:
        return ['NA' if value is pd.NA else 'NaT']
    if isinstance(value, (pd.Timestamp, datetime.datetime, np.datetime64)):
        return ['timestamp', pd.Timestamp(value).isoformat()]
    if isinstance(value, re.Pattern):
        return ['regex', value.pattern, int(value.flags)]
    if isinstance(value, decimal.Decimal):
        return ['decimal', str(value)]
    if isinstance(value, (tuple, list, range, Iterator, np.ndarray)):
        return ['tuple' if isinstance(value, tuple) else 'list', [pack(v) for v in value]]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return ['float', str(value)]
    if value is None or type(value) in (str, bool, int, float):
        return value
    raise ProtocolError('Unsupported answer type')


def unpack(value):
    if value is None or type(value) in (str, bool, int, float):
        return value
    if not isinstance(value, list) or not value:
        raise ProtocolError('Expected tagged data')
    tag, *parts = value
    if tag == 'frame':
        index, columns = map(unpack, parts[:2])
        vectors = parts[2]
        if not isinstance(index, pd.Index) or not isinstance(columns, pd.Index) or len(columns) != len(vectors):
            raise ProtocolError('Invalid table axes')
        frame = pd.DataFrame({i: unvector(v) for i, v in enumerate(vectors)}, index=index)
        frame.columns = columns
        return frame
    if tag == 'series':
        return pd.Series(unvector(parts[2]), index=unpack(parts[0]), name=unpack(parts[1]))
    if tag == 'multi':
        return pd.MultiIndex.from_arrays([unpack(i) for i in parts[0]])
    if tag == 'range':
        start, stop, step, name = parts
        if len(range(start, stop, step)) > MAX_MESSAGE:
            raise ProtocolError('Oversized index')
        return pd.RangeIndex(start, stop, step, name=unpack(name))
    if tag == 'index':
        return pd.Index(unvector(parts[1]), name=unpack(parts[0]), tupleize_cols=False)
    if tag in ('tuple', 'list'):
        items = [unpack(v) for v in parts[0]]
        return tuple(items) if tag == 'tuple' else items
    if tag == 'timestamp':
        return pd.Timestamp(parts[0])
    if tag == 'regex':
        return re.compile(parts[0], parts[1])
    if tag == 'decimal':
        return decimal.Decimal(parts[0])
    if tag == 'float':
        return {'nan': np.nan, 'inf': np.inf, '-inf': -np.inf}[parts[0]]
    if tag in ('NA', 'NaT'):
        return pd.NA if tag == 'NA' else pd.NaT
    raise ProtocolError('Unknown answer type')


def send(stream, message):
    data = json.dumps(message, allow_nan=False, separators=(',', ':')).encode() + b'\n'
    if len(data) > MAX_MESSAGE:
        raise ProtocolError('Message too large')
    pending = memoryview(data)
    while pending:
        written = stream.write(pending)
        if not written:
            raise ProtocolError('Closed data channel')
        pending = pending[written:]
    stream.flush()


def receive(stream):
    data = stream.readline(MAX_MESSAGE + 1)
    if not data:
        raise EOFError
    if len(data) > MAX_MESSAGE or not data.endswith(b'\n'):
        raise ProtocolError('Incomplete or oversized message')
    return json.loads(data)
