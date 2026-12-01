"""Открытые контрольные примеры. Запуск из ноутбука: check_task(функция)."""
import re
from collections import Counter
from datetime import timedelta
from itertools import permutations
from pathlib import Path
from reprlib import repr as short_repr

import numpy as np
import pandas as pd


def table(columns, rows):
    return pd.DataFrame(rows, columns=columns.split())


def _value(value):
    if isinstance(value, tuple) and len(value) <= 4:
        items = ', '.join(_value(item) for item in value)
        return '(' + items + (',' if len(value) == 1 else '') + ')'
    if pd.api.types.is_scalar(value) and pd.isna(value):
        return 'пропуск'
    if isinstance(value, pd.Timestamp):
        if value.tz is None and value == value.normalize():
            return str(value.date())
        return str(value)
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float):
        return format(value, '.10g')
    return short_repr(value)


def _row_label(fields, values):
    return ', '.join(f'{field}={_value(value)}' for field, value in zip(fields, values))


def _compare_frame(actual, expected, fields=(), hint='', **options):
    """Pandas решает, верен ли ответ. При расхождении показываем один пример."""
    try:
        pd.testing.assert_frame_equal(actual, expected, **options)
        return
    except AssertionError:
        pass

    if fields:
        def records(frame):
            return Counter(frame[list(fields)].itertuples(index=False, name=None))

        wanted, received = records(expected), records(actual)
        for difference, message in [(wanted - received, 'Не хватает строки'),
                                    (received - wanted, 'Лишняя строка')]:
            if difference:
                label = _row_label(fields, next(iter(difference)))
                raise AssertionError(f'{message} ({label}). {hint}'.rstrip())
    if len(actual) != len(expected):
        raise AssertionError(f'Ожидалось строк: {len(expected)}, получено: {len(actual)}. {hint}'.rstrip())

    for i in range(len(expected)):
        if not actual.index[i:i + 1].equals(expected.index[i:i + 1]):
            raise AssertionError(f'Строка {i + 1}: ожидался индекс {_value(expected.index[i])}, '
                                 f'получен {_value(actual.index[i])}. {hint}'.rstrip())
        for j, column in enumerate(expected):
            try:
                pd.testing.assert_frame_equal(actual.iloc[i:i+1, j:j+1], expected.iloc[i:i+1, j:j+1], **options)
            except AssertionError:
                location = (_row_label(fields, [expected[field].iat[i] for field in fields])
                            if fields else f'индекс={_value(expected.index[i])}')
                want, got = _value(expected.iat[i, j]), _value(actual.iat[i, j])
                if want == got:
                    raise AssertionError(f'{location}, {column}: проверьте тип значения и индекса. {hint}'.rstrip())
                target = 'нужен пропуск' if want == 'пропуск' else f'ожидалось {want}'
                raise AssertionError(f'{location}, {column}: {target}, получено {got}. {hint}'.rstrip())
    raise AssertionError(f'Значения совпали. Проверьте типы и метки индекса таблицы. {hint}'.rstrip())


def same_table(actual, expected, keys=(), ordered=False, *, identity=(), hint='', atol=1e-6):
    if not isinstance(actual, pd.DataFrame):
        raise AssertionError("Ожидалась таблица DataFrame")
    missing = expected.columns.difference(actual.columns, sort=False)
    if len(missing):
        raise AssertionError(f'В результате не хватает столбцов: {", ".join(map(str, missing))}.')
    if Counter(actual.columns) != Counter(expected.columns):
        raise AssertionError(f"Ожидались столбцы {_value(list(expected))}, получены {_value(list(actual))}.")
    actual = actual[expected.columns]
    # Порядок категорий может отличаться от порядка значений ключа.
    for col in expected:
        if isinstance(actual[col].dtype, pd.CategoricalDtype):
            actual = actual.assign(**{col: actual[col].astype(object)})
        if isinstance(expected[col].dtype, pd.CategoricalDtype):
            expected = expected.assign(**{col: expected[col].astype(object)})
    if keys and not ordered:
        # Имя произвольного индекса может совпадать с именем столбца сортировки.
        actual = actual.reset_index(drop=True)
        expected = expected.reset_index(drop=True)
    if keys:
        actual = actual.sort_values(list(keys))
        expected = expected.sort_values(list(keys))
    if not ordered:
        actual = actual.reset_index(drop=True)
        expected = expected.reset_index(drop=True)
    for col in expected:
        if len(expected) and pd.api.types.is_bool_dtype(expected[col]):
            assert pd.api.types.infer_dtype(actual[col], skipna=False) == 'boolean', (
                f'В {col} нужны логические значения True или False.')
        if expected[col].isna().any() and pd.api.types.infer_dtype(expected[col], skipna=True) == 'string':
            actual = actual.assign(**{col: actual[col].astype('string')})
            expected = expected.assign(**{col: expected[col].astype('string')})
        elif (expected[col].isna().any() and pd.api.types.is_numeric_dtype(expected[col])
              and pd.api.types.is_numeric_dtype(actual[col])):
            actual = actual.assign(**{col: actual[col].astype('Float64')})
            expected = expected.assign(**{col: expected[col].astype('Float64')})
    _compare_frame(actual, expected, keys or identity, hint, check_dtype=False, check_names=False,
                   check_exact=False, atol=atol, rtol=1e-9)


def _shared_devices(fn):
    data = table('device band', [(1,'b'), (2,'c'), (2,'c'), (1,'a'), (1,'a')])
    pairs = fn(data)
    if isinstance(pairs, pd.DataFrame) and {'device', 'band'} <= set(pairs):
        assert not pairs.duplicated(['device', 'band']).any(), 'Одну пару прибор–птица запишите только один раз.'
        assert not pairs['device'].isin([2]).any(), 'У прибора 2 две записи одной птицы. Он не общий.'
    same_table(pairs, table('device band', [(1, 'a'), (1, 'b')]), ['device', 'band'])
    more = table('device band', [(8, 'A'), (8, 'B'), (8, 'C'), (9, 'C')])
    same_table(fn(more), more.iloc[:3], ['device', 'band'])
    same_table(fn(more.iloc[[0, 3]]), more.iloc[:0], ['device', 'band'])


def _parse_band(fn):
    invalid = [None, '?MALL 1 F', 'MALL 1 F?', 'MALL 1 F\n', 'MALL\t1 F', 'MAlL 1 F',
               'MAL 1 F', 'MALLX 1 F', 'MALL 1 X', 'MALL A F', 'MALL  1 F']
    data = pd.Series(['MALL 007 F', 'GWTE 8 M', *invalid], index=range(len(invalid) + 2, 0, -1))
    expected = table('prefix number sex', [('MALL', '007', 'F'), ('GWTE', '8', 'M')]
                     + [(None, None, None)] * len(invalid))
    expected.index = data.index
    actual = fn(data)
    assert isinstance(actual, pd.DataFrame), 'Для каждого значения band нужна строка в DataFrame.'
    assert 'number' in actual and actual['number'].dropna().map(lambda n: isinstance(n, str)).all(), (
        'Оставьте номер строкой: у птицы 007 важны оба начальных нуля.')
    if actual.index.equals(data.index) and actual.loc[data == 'MALL 1 F\n'].notna().any().any():
        raise AssertionError('После F стоит перевод строки. Для такого обозначения оставьте три пропуска.')
    same_table(actual, expected, ordered=True)


def _add_clock(fn):
    data = table('date time utc_min local_min', [('2/4/21','0:01:59','2/5/21 0:01','2/4/21 18:01'), ('11/1/21','5:26:33','11/1/21 5:26','11/1/21 0:26')])
    expected = data.assign(utc=pd.to_datetime(['2021-02-05 00:01:59','2021-11-01 05:26:33'], utc=True), day=pd.to_datetime(['2021-02-04','2021-11-01']))
    data.loc[2] = ['7/1/21', '6:00:07', '7/1/21 6:00', '7/1/21 1:00']
    expected.loc[2] = [*data.loc[2], pd.Timestamp('2021-07-01 06:00:07', tz='UTC'), pd.Timestamp('2021-07-01')]
    data['band'] = ['A', 'B', 'C']
    expected['band'] = data['band']
    data = data.iloc[::-1]
    expected = expected.iloc[::-1]
    actual = fn(data.copy())
    assert isinstance(actual, pd.DataFrame) and {'utc', 'day'} <= set(actual), (
        'Верните таблицу с исходными полями и двумя новыми столбцами utc и day.')
    assert isinstance(actual.utc.dtype, pd.DatetimeTZDtype), 'utc должен иметь пояс UTC'
    assert all(stamp.utcoffset() == timedelta(0) for stamp in actual.utc), 'Для UTC ожидается нулевое смещение'
    actual = actual.assign(utc=actual.utc.dt.tz_convert('UTC'))
    assert pd.api.types.is_datetime64_dtype(actual.day.dtype), 'В day нужна местная дата типа datetime64 без пояса'
    same_table(actual, expected)


def _clock_mismatches(fn):
    # Осенью два разных UTC-момента имеют одинаковые местные часы.
    utc = pd.to_datetime(['2021-11-07 06:30:11', '2021-11-07 07:30:22',
                          '2021-02-05 00:04:59', '2021-06-05 10:22:01'], utc=True)
    data = pd.DataFrame({'utc': utc, 'utc_min': utc.strftime('%m/%d/%y %H:%M'),
                         'local_min': ['11/7/21 1:30', '11/7/21 1:30',
                                                  '2/4/21 18:04', '6/5/21 7:22']})
    # Последняя запись расходится с обоими способами пересчёта.
    assert tuple(fn(data)) == (2, 1), 'Сравните местные даты и минуты, в том числе при переводе часов.'
    assert tuple(fn(data.iloc[:2].copy())) == (1, 0), 'У двух осенних записей одинаковое местное время.'
    wrong_date = data.iloc[[2]].assign(local_min='2/5/21 18:04')
    assert tuple(fn(wrong_date)) == (1, 1), 'Часы и минуты совпали, но местная дата отличается на сутки.'



def _intervals(fn):
    start = pd.Timestamp('2021-02-01 12:34:00', tz='UTC')
    gaps = [np.nan, 75, 75.5, 135, 135.5, 1440, 1440.5]
    elapsed = np.cumsum([0, *gaps[1:]])
    labels = [None, 'до 75 мин', 'до 135 мин', 'до 135 мин', 'до суток', 'до суток', 'больше суток']
    data = pd.DataFrame({'band': 'A', 'utc': start + pd.to_timedelta(elapsed, unit='min')})
    data.loc[len(data)] = ['B', start]
    data = data.assign(x=[0, 3, 5, 6, 8, 10, 12, 1], y=[4, 3, 5, 8, 9, 3, 2, 0])
    expected = data.assign(gap_min=[*gaps, np.nan], gap_class=[*labels, None])
    actual = fn(data.iloc[[5, 1, 7, 4, 3, 0, 2, 6]].copy())
    if isinstance(actual, pd.DataFrame) and {'band', 'utc', 'gap_min'} <= set(actual):
        last_a = actual.loc[(actual['band'] == 'A') & (actual['utc'] == data.at[6, 'utc']), 'gap_min']
        if len(last_a) == 1 and pd.notna(last_a.iloc[0]) and last_a.iloc[0] == 0.5:
            raise AssertionError('Пауза длилась сутки и 30 секунд. Ожидалось 1440,5 минуты, получилось 0,5.')
    same_table(actual, expected)


def _add_steps(fn):
    utc = pd.date_range('2021-02-04 04:30', periods=4, freq='h', tz='UTC')
    data = table('band utc x y', [('A', utc[0], 0, 0), ('A', utc[1], 3, 4),
                                 ('A', utc[3], 3, 4), ('B', utc[1], 100, 200),
                                 ('B', utc[2], 97, 196)])
    data['day'] = data.utc.dt.tz_convert('America/Chicago').dt.tz_localize(None).dt.normalize()
    data['gap_min'] = [np.nan, 60., 120., np.nan, 60.]
    same_table(fn(data), data.assign(step_m=[np.nan, 5., 0., np.nan, 5.]), ['band', 'utc'],
               hint='У первой позиции каждой птицы ещё нет предыдущей точки.')


def _coverage(fn):
    day = pd.Timestamp('2021-02-04')
    records = []
    for band,minutes in [('A',[1440,45,75]+[60]*21),('B',[60]*23+[76]),('C',[60]*23),('D',[60]*23+[44])]:
        origin = day.tz_localize('UTC')
        for t, gap in zip(np.cumsum([0]+minutes[1:]), minutes):
            records.append((band, day, origin+pd.Timedelta(minutes=int(t)),gap))
    tomorrow = day + pd.Timedelta(days=1)
    records.append(('A',tomorrow,tomorrow.tz_localize('UTC'),60))
    for i in range(25):
        records.append(('E', day, day.tz_localize('UTC') + pd.Timedelta(minutes=55*i), 55))
    data = table('band day utc gap_min',records)
    data = data.assign(x=0., y=0., step_m=0.)
    expected = table('band day n eligible',[('A',day,24,True),('B',day,24,False),('C',day,23,False),('D',day,24,False),('A',tomorrow,1,False)])
    expected.loc[len(expected)] = ['E', day, 25, False]
    bird_b = data.band == 'B'
    same_table(fn(data.loc[bird_b]), expected.loc[expected.band == 'B'], ['band', 'day'],
               hint='У B за сутки 24 позиции, но один внутренний интервал длится 76 минут.')
    same_table(fn(data), expected, ['band','day'],
               hint='Для допуска нужны ровно 24 позиции и 23 внутренних интервала от 45 до 75 минут.')


def _check_sky_pattern(pattern):
    assert isinstance(pattern, (str, re.Pattern)), 'Запишите регулярное выражение в sky_pattern.'
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        raise AssertionError(f'Проверьте синтаксис регулярного выражения: {exc}') from exc
    assert compiled.groups == 2, 'Нужны две группы захвата: сначала код, затем высота.'
    cases = [
        ('SCT:04 12 BKN:07 35', [('SCT', '12'), ('BKN', '35')]),
        ('FEW:02 3 OVC:08 100 VV:09 0', [('FEW', '3'), ('OVC', '100'), ('VV', '0')]),
        ('BKN:07 9 BKN:07 23', [('BKN', '9'), ('BKN', '23')]),
        ('SKC:00 10 BKN:07 9 XX:04 12', [('BKN', '9')]),
        ('CLR:00 X:07 12 XBKN:07 12 BKN:7 12 OVC:08 1000', []),
    ]
    for report, expected in cases:
        assert compiled.findall(report) == expected, (
            f'Для {report!r} ожидались пары {expected}.')


def _check_sky_column(fn, field, values):
    index = pd.MultiIndex.from_tuples(
        [(6, 0), (6, 1), (6, 2), (3, 0), (8, 0), (8, 1), (2, 0), (2, 1)],
        names=[None, 'match'],
    )
    matches = pd.DataFrame({
        'code': ['BKN', 'BKN', 'OVC', 'VV', 'SCT', 'FEW', 'SCT', 'VV'],
        'height': ['9', '23', '100', '0', '12', '3', '2', '17'],
    }, index=index)
    expected = pd.Series(values, index=[6, 3, 8, 2], name=field, dtype='Float64')
    for tokens, wanted in [(matches, expected), (matches.iloc[:0], expected.iloc[:0])]:
        actual = fn(tokens)
        assert isinstance(actual, pd.Series), 'Верните Series с номерами сводок в индексе.'
        assert actual.index.is_unique and actual.index.isin(wanted.index).all(), (
            'В индексе нужны номера сводок, по одному на каждую.')
        assert pd.api.types.infer_dtype(actual, skipna=True) in (
            'integer', 'floating', 'mixed-integer-float', 'decimal', 'empty'
        ), f'В {field} ожидаются числа.'
        aligned = actual.reindex(wanted.index).astype('Float64')
        if field == 'layers':
            aligned = aligned.fillna(0)
        elif not aligned.empty and pd.notna(aligned.loc[6]) and aligned.loc[6] == 10000:
            raise AssertionError('У сводки 6 высоты 9, 23 и 100 сотен футов. Числовой минимум даёт 900 футов.')
        _compare_frame(aligned.to_frame(field), wanted.to_frame(), check_names=False)


def _count_layers(fn):
    _check_sky_column(fn, 'layers', [3, 0, 2, 1])


def _ceiling_heights(fn):
    _check_sky_column(fn, 'ceiling_ft', [900, 0, None, 1700])


def _clouds(fn):
    data = pd.Series([
        'BKN:07 55 FEW:02 2 BKN:07 13', None, 'CLR:00', '3', 'OVC:08 1 SCT:04 15',
        'BKN:07 9 BKN:07 23 OVC:08 100', 'VV:09 1', 'BKN:07 50 OVC:08 8',
        'VV:09 0', 'FEW:02 4 SCT:04 10', 'X:10 0', 'BKN:07 250',
        'BKN:07 1000', 'SCT:04 3 OVC:08 7 VV:09 2',
    ], index=[3, 0, 5, 4, 1, 8, 3, 2, 9, 7, 10, 11, 12, 13])
    expected = table('layers ceiling_ft', [
        (3, 1300), (0, None), (0, None), (0, None), (2, 100), (3, 900), (0, 100),
        (2, 800), (0, 0), (2, None), (0, None), (1, 25000), (0, None), (2, 200),
    ])
    expected.index = data.index
    actual = fn(data)
    if isinstance(actual, pd.DataFrame) and 'ceiling_ft' in actual and actual.index.equals(data.index):
        height = actual['ceiling_ft'].iloc[5]
        if pd.notna(height) and height == 10000:
            raise AssertionError('В сводке высоты 9, 23 и 100 сотен футов. Ожидалось 900 футов, получилось 10 000.')
    same_table(actual, expected, ordered=True)


def _attach_weather(fn):
    data = table('band station report_time',[('A','x','1'),('B','y','1'),('C','x','2'),('D','x','1')])
    data['step_m'] = [np.nan, 12., 1., 25.]
    wx = table('station report_time sky',[('y','1','fog'),('x','1','clear')])
    wx = wx.assign(layers=[2,1], ceiling_ft=[800,1100], phenomena=['BR','SN'])
    expected = data.assign(sky=['clear','fog',np.nan,'clear'], layers=[1,2,np.nan,1],
                           ceiling_ft=[1100,800,np.nan,1100], phenomena=['SN','BR',np.nan,'SN'])
    same_table(fn(data.copy(),wx.copy()), expected, identity=['band', 'station', 'report_time'],
               hint='Сохраните каждую GPS-позицию, даже если для неё нет сводки.')
    try:
        fn(data, pd.concat([wx,wx.iloc[:1]]))
    except ValueError:
        return
    raise AssertionError('При повторе ключа сводки ожидается ValueError')


def _snow_counts(fn):
    data = table('station report_time phenomena',[('A','1','-SN:03 |SN |'),('A','1','-SN:03 |SN |'),
                                                  ('B','1','|SN |'),('A','2','BLSN'),('B','2',None)])
    assert tuple(fn(data)) == (3,2), 'Ожидались 3 GPS-записи и 2 сводки'
    assert tuple(fn(data.iloc[-2:].copy())) == (0, 0), 'В BLSN нет отдельного кода SN.'
    two_reports = data.iloc[[0, 0]].assign(report_time=['1', '2'])
    assert tuple(fn(two_reports)) == (2, 2), 'Одна станция передала две снежные сводки в разное время.'
    longer_codes = data.iloc[:2].assign(phenomena=['BLSN', 'SNOW'])
    assert tuple(fn(longer_codes)) == (0, 0), 'Проверьте обе границы отдельного слова SN.'


def _race_table(fn):
    day = pd.Timestamp('2021-02-04')
    tomorrow = day + pd.Timedelta(days=1)
    # От 07:00 до 08:15 и 09:05 UTC. Первую позицию нового дня
    # от последней вчерашней отделяет ненулевой шаг, который в путь дня не входит.
    data = table('band day utc x y', [('A', day, 420, 1, 2), ('A', day, 495, 4, 6),
                                    ('A', day, 545, 7, 2), ('B', day, 420, 10, 20),
                                    ('A', tomorrow, 1860, 20, 5)])
    data.utc = day.tz_localize('UTC') + pd.to_timedelta(data.utc, unit='min')
    data['step_m'] = [np.nan, 5., 5., np.nan, np.hypot(13, 3)]
    days = table('band day n eligible',[('A',day,3,True),('B',day,1,False),('A',tomorrow,1,False)])
    data = data.iloc[[2, 4, 0, 3, 1]]
    same_table(fn(data,days), table('band day path_m net_m',[('A',day,10.,6.)]),
               identity=['band', 'day'], hint='У A два шага по 5 м, а от старта до финиша 6 м.')
    days.loc[days.day.eq(tomorrow), 'eligible'] = True
    same_table(fn(data, days), table('band day path_m net_m', [
        ('A', day, 10., 6.), ('A', tomorrow, 0., 0.)
    ]), ['band', 'day'])
    same_table(fn(data, days.loc[days.day.eq(tomorrow)]),
               table('band day path_m net_m', [('A', tomorrow, 0., 0.)]))


    # Дробные метры: округление внутри решения меняет путь и удаление.
    # Допуск совпадает с проверкой протокола на учебном архиве.
    fractional = table('band day utc x y', [
        ('A', day, 0, 0., 0.), ('A', day, 60, 2074.7875, 0.),
        ('A', day, 120, 4149.575, 0.),
        ('B', day, 0, 10., 20.), ('B', day, 60, 11.25, 22.5),
        ('B', day, 120, 9.5, 23.75),
    ])
    fractional.utc = day.tz_localize('UTC') + pd.to_timedelta(fractional.utc, unit='min')
    fractional['step_m'] = [np.nan, 2074.7875, 2074.7875,
                            np.nan, np.hypot(1.25, 2.5), np.hypot(1.75, 1.25)]
    admissions = table('band day n eligible', [('A', day, 3, True), ('B', day, 3, True)])
    expected = table('band day path_m net_m', [
        ('A', day, 4149.575, 4149.575),
        ('B', day, np.hypot(1.25, 2.5) + np.hypot(1.75, 1.25), np.hypot(.5, 3.75)),
    ])
    same_table(fn(fractional.iloc[[5, 1, 3, 0, 4, 2]], admissions), expected,
               ['band', 'day'], atol=.015,
               hint='Сохраните дробные метры. Округляйте только при отображении таблицы.')


def _ceiling_table(fn):
    data = table('sky ceiling_ft light gap_min step_m', [
        ('VV:09 0', 0, 'Day', 45, 2), ('BKN:07 9', 900, 'Day', 60, 8),
        ('OVC:08 7', 700, 'Day', 75, 50), ('VV:09 0', 0, 'Day', 44, 100),
        ('BKN:07 7', 700, 'Day', 76, 250), ('BKN:07 10', 1000, 'Night', 60, 15),
        ('OVC:08 29', 2900, 'Night', 60, 35), ('OVC:08 30', 3000, 'Day', 60, 45),
        ('CLR:00', None, 'Night', 60, 1), ('CLR:00', None, 'Night', 60, 4),
        ('SCT:04 30', None, 'Night', 60, 100), ('FEW:02 3', None, 'Day', 60, 33),
        (None, None, 'Day', 60, 2), ('3', None, 'Day', 60, 7), ('X:10 0', None, 'Day', 60, 50),
    ])
    data['layers'] = [0, 1, 1, 0, 1, 1, 1, 1, 0, 0, 1, 1, np.nan, 0, 0]
    labels = ['ниже 1000', '1000–2999', 'от 3000', 'без потолка', 'неизвестно']
    expected = pd.DataFrame({'Day': [8, np.nan, 45, 33, 7], 'Night': [np.nan, 25, np.nan, 4, np.nan]}, index=labels)
    _same_pivot(fn(data), expected)
    # Даже в срезе с одной категорией нужны все строки и обе фазы освещения.
    partial = pd.DataFrame(np.nan, index=labels, columns=['Day', 'Night'])
    partial.loc['ниже 1000', 'Day'] = 2
    _same_pivot(fn(data.iloc[:1].copy()), partial)


def _compare_days(fn):
    data = table('day band path_m net_m',[(1,'A',10,7),(1,'B',9,8),(2,'A',3,3),(3,'A',2,1),(3,'B',1,0)])
    expected = table('day birds_n changed',[(1,2,True),(3,2,False)])
    tied = table('day band path_m net_m', [
        (4, 'A', 10, 5), (4, 'B', 10, 7), (4, 'C', 9, 7),
        (5, 'A', 10, 8), (5, 'B', 10, 7),  # A, B → A
        (6, 'A', 10, 8), (6, 'B', 9, 8),   # A → A, B
        (7, 'A', 10, 8), (7, 'B', 10, 8), (7, 'C', 9, 5),
    ])
    data = pd.concat([data, tied], ignore_index=True)
    expected = pd.concat([expected, table('day birds_n changed', [
        (4, 3, True), (5, 2, True), (6, 2, True), (7, 3, False),
    ])], ignore_index=True)
    for frame in (data,expected):
        frame['day'] = pd.Timestamp('2021-02-01') + pd.to_timedelta(frame.day,unit='D')
    tie_day = pd.Timestamp('2021-02-06')
    same_table(fn(data.loc[data.day == tie_day], 2), expected.loc[expected.day == tie_day], ['day'],
               hint='По пути лидируют A и B, по удалению только A.')
    same_table(fn(data,2),expected,['day'])
    singleton = data.loc[data.day == pd.Timestamp('2021-02-03')]
    same_table(fn(singleton, 1), singleton[['day']].assign(birds_n=1, changed=False), ['day'])
    same_table(fn(data,4),expected.iloc[0:0],['day'])


def _hourly_steps(fn):
    rows = [
        ('A', 'S1', '2021-02-04 11:00', 0, 0, np.nan), ('A', 'S1', '2021-02-04 12:00', 3, 4, 60.),
        ('A', 'S1', '2021-02-04 13:30', 3, 10, 90.), ('A', 'S1', '2021-02-04 14:20', 3, 13, 50.),
        ('B', 'S1', '2021-02-04 11:10', 0, 0, np.nan), ('B', 'S1', '2021-02-04 12:05', 6, 8, 55.),
        ('D', 'S1', '2021-02-04 11:00', 0, 0, np.nan), ('D', 'S1', '2021-02-04 12:00', 0, 30, 60.),
        # 1 ноября 2021 года в Арканзасе ещё летнее время: UTC−5. Местный час берётся из local_min.
        ('C', 'S2', '2021-11-01 12:00', 0, 0, np.nan), ('C', 'S2', '2021-11-01 13:00', 0, 2, 60.),
        ('C', 'S2', '2021-11-01 13:45', 0, 2.5, 45.), ('C', 'S2', '2021-11-01 15:00', 0, 7.5, 75.),
        ('C', 'S2', '2021-11-01 15:44', 0, 207.5, 44.),
    ]
    data = table('band species utc x y gap_min', rows).sort_values(['band', 'utc'])
    data.utc = pd.to_datetime(data.utc, utc=True)
    local = data.utc.dt.tz_convert('America/Chicago')
    # Формат файла: месяц, день и час без ведущих нулей, например 11/1/21 8:00.
    data['local_min'] = (local.dt.month.astype(str) + '/' + local.dt.day.astype(str) + local.dt.strftime('/%y ')
                         + local.dt.hour.astype(str) + local.dt.strftime(':%M'))
    expected = pd.DataFrame({'S1': [10., 3., np.nan], 'S2': [np.nan, 1.25, 5.]}, index=[6, 8, 10])
    dx = data.groupby('band').x.diff()
    dy = data.groupby('band').y.diff()
    data['step_m'] = np.hypot(dx, dy)
    _same_pivot(fn(data), expected)


def _same_pivot(actual, expected):
    assert isinstance(actual, pd.DataFrame), 'Ожидалась сводная таблица DataFrame.'
    assert Counter(actual.index) == Counter(expected.index), (
        f'Ожидались строки {_value(list(expected.index))}, получены {_value(list(actual.index))}.')
    assert Counter(actual.columns) == Counter(expected.columns), (
        f'Ожидались столбцы {_value(list(expected.columns))}, получены {_value(list(actual.columns))}.')
    actual = actual.loc[expected.index, expected.columns]
    for column in expected:
        numeric = pd.api.types.infer_dtype(actual[column], skipna=True)
        assert numeric in ('floating', 'integer', 'mixed-integer-float', 'decimal', 'empty'), (
            f'В {column} ожидаются числа или пропуски.')
    _compare_frame(actual.astype('Float64'), expected.astype('Float64'), check_names=False,
                   check_index_type=False, check_column_type=False, check_categorical=False, atol=1e-6)


def _unfair_days(fn):
    # При ничьей по удалению места идут 1, 1, 3. Среди лидеров по пути
    # на двух датах сразу несколько птиц с наихудшим местом.
    data = table('day band path_m net_m', [
        (1, 'A', 12, 1), (1, 'B', 12, 1), (1, 'C', 11, 8), (1, 'D', 10, 8),
        (2, 'A', 10, 9), (2, 'B', 12, 1), (2, 'C', 10, 8),
        (3, 'A', 12, 4), (3, 'B', 11, 2),
        # Два чемпиона по пути, но только B имеет худшее место этой даты (2).
        (4, 'A', 12, 10), (4, 'B', 12, 9), (4, 'C', 10, 8),
        (4, 'D', 9, 7), (4, 'E', 8, 6),
    ])
    data['day'] = pd.Timestamp('2021-02-01') + pd.to_timedelta(data.day, unit='D')
    expected = data.iloc[[0, 1, 5]].assign(net_rank=[3, 3, 3], birds_n=[4, 4, 3])
    same_table(fn(data.copy(), 3), expected, ['day', 'band'],
               hint='Худшее место ищем среди чемпионов всех допущенных дат. Его могут разделить несколько птиц.')
    same_table(fn(data.copy(), 4), expected.iloc[:2], ['day', 'band'])
    worst_among_five = data.loc[(data.day == data.day.max()) & (data.band == 'B')]
    same_table(fn(data.copy(), 5), worst_among_five.assign(net_rank=2, birds_n=5), ['day', 'band'],
               hint='Обе птицы выиграли по пути. По удалению у A первое место, у B второе.')
    same_table(fn(data.copy(), 6), expected.iloc[:0], ['day', 'band'])


def try_example(fn, *args):
    """Показать ответ на примере до автопроверки."""
    if not callable(fn):
        print('Для пробы передайте функцию из ячейки решения.')
        return None
    try:
        return fn(*args)
    except NotImplementedError as exc:
        print(str(exc) or 'Заполните функцию и запустите пример ещё раз.')
    except Exception as exc:
        print(f'{getattr(fn, "__name__", type(fn).__name__)}: {type(exc).__name__}: {exc}')


def check_task(fn, *, needs=None):
    """Вернуть True при успехе и показать первое расхождение при ошибке."""
    name = getattr(fn, '__name__', None)
    test = globals().get('_' + name) if isinstance(name, str) else None
    if not callable(fn) or not callable(test):
        print('Передайте функцию с именем из условия задания.')
        return False

    def run(*args):
        inputs = [(arg, arg.copy(deep=True)) for arg in args if isinstance(arg, (pd.DataFrame, pd.Series))]
        result = fn(*args)
        if result is None or result is Ellipsis:
            raise AssertionError('Функция не вернула результат. Проверьте строку с return.')
        for arg, before in inputs:
            if not arg.equals(before):
                raise AssertionError('Входные данные изменились. Верните новую таблицу или Series.')
        return result

    try:
        test(run)
    except NotImplementedError as exc:
        print(str(exc) or 'Сначала заполните решение.')
    except AssertionError as exc:
        print(f'{name}: {exc or "В решении не выполнилось условие assert."}')
    except Exception as exc:
        print(f'{fn.__name__}: {type(exc).__name__}: {exc}')
    else:
        print(f'{fn.__name__}: контрольные примеры пройдены.')
        if needs:
            pending = [name for name, value in needs.items() if value is None]
            if pending:
                print('Для расчёта на архиве выполните ' + ', '.join(pending) + '.')
                return False
        return True
    return False


def _thin_tracks(fn):
    rows = []
    start = pd.Timestamp('2021-02-04', tz='UTC')
    for band, offset, count in [('A', 0, 4), ('A', 1, 5), ('B', 0, 1), ('B', 1, 2)]:
        day = start.tz_localize(None) + pd.Timedelta(days=offset)
        for i in range(count):
            utc = start + pd.Timedelta(days=offset, hours=i)
            rows.append((band, day, utc, len(rows), i))
    data = table('band day utc x y', rows)
    shifts = data.groupby('band')[['x', 'y']].diff()
    data = data.assign(species='MALL', step_m=np.hypot(shifts.x, shifts.y))
    shuffled = data.sample(frac=1, random_state=7)
    for k, keep in [(1, list(range(12))), (2, [0, 2, 3, 4, 6, 8, 9, 10, 11]),
                    (3, [0, 3, 4, 7, 8, 9, 10, 11]), (25, [0, 3, 4, 8, 9, 10, 11])]:
        same_table(fn(shuffled.copy(), k), data.iloc[keep], identity=['band', 'day', 'utc'],
                   hint=f'При k={k} отсчитывайте точки заново для каждой птицы и суток. Сохраните финиш.')


def _cup_at_step(fn):
    # У A и B в первый день одинаковый путь. Через точку B сохранит весь
    # путь, а у A исчезнет перелёт туда и обратно.
    first_day = pd.Timestamp('2021-02-04')
    records = []
    admissions = []
    protocol = []
    tracks = [
        (0, 'A', [0, 4, 0], True), (0, 'B', [0] * 23 + [8], True), (0, 'Z', [0, 100], False),
        (1, 'A', [0, 3, 6, 2], True), (1, 'B', [0, 2, 5], True), (2, 'A', [2], True),
        (3, 'A', [0, 5, 2, 8], True), (3, 'B', [0, 4, 8], True),  # A → A, B
        # При k=2 обе петли пропадают, при k=3 петля A видна, при k=23 снова ничья.
        (4, 'A', [0, 0, 0, 4, 0], True), (4, 'B', [0, 4, 0, 0, 0], True),
    ]
    for offset, band, x, eligible in tracks:
        day = first_day + pd.Timedelta(days=offset)
        count = 24 if eligible else 23
        coords = np.pad(x, (0, count - len(x)), mode='edge')
        utc = pd.date_range(day.tz_localize('UTC'), periods=count, freq='h')
        for t, distance in zip(utc, coords):
            x_pos, y_pos = (0, distance) if offset == 1 else (distance, 0)
            records.append((band, day, t, x_pos, y_pos))
        admissions.append((band, day, count, eligible))
        if eligible:
            protocol.append((band, day, np.abs(np.diff(coords)).sum(), abs(coords[-1] - coords[0])))
    steps = table('band day utc x y', records).sort_values(['band', 'utc'])
    shifts = steps.groupby('band')[['x', 'y']].diff()
    steps['step_m'] = np.hypot(shifts.x, shifts.y)
    steps['gap_min'] = steps.groupby('band').utc.diff().dt.total_seconds().div(60)
    days = table('band day n eligible', admissions)
    races = table('band day path_m net_m', protocol).sample(frac=1, random_state=8)

    def check_cup(positions, admissions, protocol, k, threshold, expected, clue):
        result = fn(positions.copy(), admissions.copy(), protocol.copy(), k, threshold)
        try:
            counts = tuple(result)
        except TypeError:
            raise AssertionError('Верните два числа: дни со сменой лидеров и все дни сравнения.')
        if counts != expected:
            raise AssertionError(f'При k={k} и пороге {threshold} ожидалась пара {expected}, '
                                 f'получено {_value(counts)}. {clue}')

    for offset, k, expected, clue in [
        (1, 1, (0, 1), '5 февраля меняется только координата y. При k=1 все точки сохранены.'),
        (3, 2, (1, 1), '7 февраля сначала лидирует A, после прореживания лидируют A и B.'),
        (4, 3, (1, 1), '8 февраля при k=3 сохраняется поворот A, а у B остаются точки на старте.'),
    ]:
        day = first_day + pd.Timedelta(days=offset)
        check_cup(steps.loc[steps.day == day], days.loc[days.day == day], races.loc[races.day == day],
                  k, 2, expected, clue)
    for k, threshold, expected in [(1, 2, (0, 4)), (2, 2, (2, 4)), (3, 2, (4, 4)), (23, 2, (3, 4)),
                                   (2, 1, (2, 5)), (2, 3, (0, 0))]:
        check_cup(steps, days, races, k, threshold, expected,
                  'Первое число считает смены состава лидеров, второе – все допущенные дни.')
    # В исходном протоколе первого дня осталась одна птица. При пороге 2 этот день выпадает.
    subset = races.loc[(races.day != first_day) | (races.band == 'A')]
    check_cup(steps, days, subset, 2, 2, (1, 3),
              'В переданном races за 4 февраля осталась одна птица. День выпадает из сравнения.')


def _archive_tracks():
    source = pd.read_csv(Path(__file__).resolve().parents[1] / 'data/fixes.csv.gz')
    minute = pd.to_datetime(source.utc_min, format='%m/%d/%y %H:%M', utc=True)
    seconds = pd.to_timedelta(source.time.str.split(':').str[-1].astype(int), unit='s')
    local = pd.to_datetime(source.local_min, format='%m/%d/%y %H:%M')
    return source.assign(utc=minute + seconds, day=local.dt.normalize()).sort_values(['band','day','utc'])


def _check_protocol(answer):
    cols = ['band','day','path_m','net_m']
    assert isinstance(answer, pd.DataFrame) and set(answer.columns) == set(cols), 'Проверьте четыре поля протокола.'
    records = []
    for (band, day), track in _archive_tracks().groupby(['band','day']):
        gaps = track.utc.diff().iloc[1:].dt.total_seconds()
        if len(track) == 24 and gaps.between(45*60, 75*60).all():
            coords = track[['x','y']].to_numpy()
            path = np.linalg.norm(np.diff(coords, axis=0), axis=1).sum()
            net = np.linalg.norm(coords[-1] - coords[0])
            records.append((band, day, path, net))
    expected = pd.DataFrame(records, columns=cols).set_index(cols[:2]).sort_index()
    actual = answer.set_index(cols[:2])
    assert actual.index.is_unique, 'В протоколе нужна одна строка на птицу за сутки.'
    assert len(actual) == len(expected), f'Допущенных пар птица–дата: ожидалось {len(expected)}, получено {len(actual)}.'
    positions = actual.index.get_indexer(expected.index)
    assert (positions >= 0).all(), 'Сверьте птиц и местные даты с таблицей допуска.'
    actual = actual.iloc[positions]
    for field in ('path_m','net_m'):
        ok = np.isclose(actual[field], expected[field], atol=.015, rtol=1e-9)
        if not ok.all():
            i = np.flatnonzero(~ok)[0]
            band, day = expected.index[i]
            raise AssertionError(f'Проверьте {field} у {band} за {day:%Y-%m-%d}: '
                                 f'ожидалось {expected[field].iat[i]:.3f} м, получено {_value(actual[field].iat[i])}.')


def _check_value(key, answer):

    if key == 'sky_pattern':
        _check_sky_pattern(answer)
    elif key in ('species_counts', 'bird_counts', 'species_codes'):
        cases = {
            'species_counts': {'MALL':18220,'AGWT':16169,'AMWI':14866},
            'bird_counts': {'MALL':31,'AGWT':52,'AMWI':38},
            'species_codes': {'MALL':'MALL','GWTE':'AGWT','AMWI':'AMWI'},
        }
        expected = pd.Series(cases[key])
        assert isinstance(answer, pd.Series), 'Ожидалась Series с кодами в индексе.'
        assert answer.index.is_unique and len(answer) == len(expected), 'Для каждого кода нужна одна строка.'
        for code in expected.index:
            assert code in answer.index, f'В индексе должна быть строка для кода {code}.'
        aligned = answer.reindex(expected.index)
        _compare_frame(aligned.to_frame(key), expected.to_frame(key), check_names=False,
                       check_dtype=False, check_categorical=False)
    elif key in ('first_position', 'first_fix', 'evening_index'):
        source = pd.read_csv(Path(__file__).resolve().parents[1] / 'data/fixes.csv.gz')
        if key in ('first_position', 'first_fix'):
            assert list(answer.columns) == ['band','device','x','y'], 'Проверьте порядок столбцов.'
            same_table(answer,source.loc[:0,['band','device','x','y']])
        else:
            crossed = source.utc_min.str.split().str[0] != source.local_min.str.split().str[0]
            expected = source.index[crossed]
            assert isinstance(answer, pd.Index), 'Верните pd.Index с метками исходных записей.'
            assert len(answer) == len(expected), f'Записей с разными датами: ожидалось {len(expected)}, получено {len(answer)}.'
            try:
                pd.testing.assert_index_equal(answer, expected, exact=False, check_names=False)
            except AssertionError:
                for i, (got, want) in enumerate(zip(answer, expected)):
                    if not answer[i:i+1].equals(expected[i:i+1]):
                        raise AssertionError(f'На позиции {i} ожидался индекс {_value(want)}, получен {_value(got)}. '
                                             'Сохраните порядок записей в файле.')
                raise AssertionError('Проверьте тип меток исходного индекса.')
    elif key == 'cup_by_step':
        intervals = [1, 2, 3, 4, 6, 8, 12, 23]
        expected = pd.DataFrame({'k': intervals, 'changed_days': [0, 6, 12, 12, 19, 22, 23, 45],
                                 'total_days': [95] * len(intervals)})
        same_table(answer, expected, ['k'])
    elif key == 'races':
        _check_protocol(answer)
    else:
        expected = {'clock_mismatches': (47, 0),
                    'sample_layers':[('BKN','9'),('BKN','23'),('OVC','100')], 'stricter':((45,95),(20,44))}
        if key in ('sample_layers', 'stricter'):
            answer = tuple(tuple(pair) for pair in answer)
            expected[key] = tuple(expected[key])
        elif key == 'clock_mismatches':
            answer = tuple(answer)
        clues = {'sample_layers': 'Проверьте порядок пар и оставьте высоты строками.',
                 'clock_mismatches': 'Первое число – для фиксированного смещения, второе – для America/Chicago.',
                 'stricter': 'Проверьте пороги 5 и 10. В каждой паре сначала спорные дни, затем все допущенные.'}
        assert answer == expected[key], f'Получено {_value(answer)}. {clues[key]}'


def check(key, answer):
    """Проверить значение на учебной выгрузке и сообщить о расхождении."""
    if answer is Ellipsis or answer is None:
        print('Заполните расчёт и снова запустите ячейку.')
        return False
    try:
        _check_value(key,answer)
    except AssertionError as exc:
        print(f'{key}: {exc}')
        return False
    except Exception as exc:
        print(f'{key}: {type(exc).__name__}: {exc}')
        return False
    print('Результат проверен.')
    return True


def check_joins(by_station, by_report, join_sizes):
    """Проверить обе таблицы из опыта с тремя позициями."""
    if any(value is Ellipsis for value in (by_station, by_report, join_sizes)):
        print('Сначала заполните оба соединения и пару размеров.')
        return False
    try:
        positions = table('band station report_time', [('A', 'X', 1), ('B', 'X', 1), ('A', 'X', 2)])
        reports = table('station report_time sky', [('X', 1, 'CLR:00'), ('X', 2, 'BKN:07 20')])
        full_key = ['station', 'report_time']
        expected = positions.merge(reports, on=full_key, how='left')
        same_table(by_report[expected.columns], expected, keys=['band', 'station', 'report_time'])

        # Суффиксы повторяющихся имён студент выбирает сам.
        expected = positions.merge(reports, on='station', how='left', suffixes=('_gps', '_weather'))
        fields = ['band', 'station', 'sky']
        time_fields = [name for name in by_station if name not in fields]
        expected_pairs = Counter(expected[fields + ['report_time_gps', 'report_time_weather']]
                                 .itertuples(index=False, name=None))
        matched = any(
            Counter(by_station[fields + [gps, weather]].itertuples(index=False, name=None)) == expected_pairs
            for gps, weather in permutations(time_fields, 2)
        )
        assert matched, 'Сверьте время у каждой GPS-позиции и время присоединённой сводки.'
        assert tuple(join_sizes) == (len(by_station), len(by_report)), 'Сверьте размеры обеих таблиц.'
    except Exception as exc:
        print(f'Соединение: {type(exc).__name__}: {exc}')
        return False
    print('Пары птица–погода и размеры обеих таблиц проверены.')
    return True

