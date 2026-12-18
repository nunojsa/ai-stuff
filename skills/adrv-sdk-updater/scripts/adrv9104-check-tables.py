#!/usr/bin/env python3
"""Check that the adrv9104 gain/atten table headers match the SDK CSVs.

Usage: adrv9104-check-tables.py <driver-dir> <sdk-gain-tables-dir>

Parses the headers independently of adrv9104-gen-tables.py. Exits 0 when every
table matches, 1 otherwise.
"""
import csv
import glob
import os
import re
import sys

ok = True


def check(cond, msg):
    global ok
    if not cond:
        ok = False
    print(('  OK   ' if cond else '  FAIL ') + msg)


def find_csv(gt, pattern):
    files = sorted(glob.glob(os.path.join(gt, pattern)))
    if len(files) != 1:
        sys.exit(f'expected exactly one {pattern} in {gt}, found {files}')
    return files[0]


def header_tables(path):
    with open(path) as f:
        txt = f.read()
    defines = {m[0]: int(m[1]) for m in re.findall(r'#define\s+(\w+)\s+(-?\d+)', txt)}
    tables = {}
    for name, body in re.findall(r'static const \w+ (\w+)\[\] = \{(.*?)\n\};', txt, re.S):
        tables[name] = [{k: int(v) for k, v in re.findall(r'\.(\w+)\s*=\s*(-?\d+)', entry)}
                        for entry in re.findall(r'\{([^{}]*)\}', body)]
    return defines, tables


def read_csv(path):
    with open(path, newline='') as f:
        r = csv.reader(f)
        hdr = [h.strip() for h in next(r)]
        return [dict(zip(hdr, (int(c) for c in row))) for row in r if row]


def compare(rows, table, expected):
    mism = []
    for n, (r, h) in enumerate(zip(rows, table)):
        for field, value in expected(r).items():
            if value != h.get(field, 0):
                mism.append((n, field, value, h.get(field, 0)))
    check(not mism, 'all values match' +
          ('' if not mism else f': {mism[:10]} ... ({len(mism)} total, (row, field, csv, header))'))


def rx_expected(r):
    # Same column mapping as adi_adrv9001_Utilities_RxGainTable_Load()
    return {'rxFeGain': r['FE Control Word'], 'extControl': r['Ext Control'],
            'adcTiaGain': (r['ADC Control'] << 1) | r['TIA Control'],
            'digGain': r['Digital Gain'], 'phaseOffset': r['Phase Offset']}


def tx_expected(r):
    return {'txAttenHp': r['Tx Atten Hp'], 'txAttenMult': r['Tx Atten Mult']}


def check_table(path, rows, table, key, expected):
    idx = [r[key] for r in rows]
    check(len(rows) == len(table), f'rows: csv={len(rows)} header={len(table)}')
    check(idx == list(range(idx[0], idx[0] + len(idx))), f'csv indices contiguous {idx[0]}..{idx[-1]}')
    compare(rows, table, expected)
    return idx


def main():
    drv, gt = sys.argv[1], sys.argv[2]
    rxd, rxt = header_tables(os.path.join(drv, 'adrv9104-rx-gain-table.h'))
    txd, txt = header_tables(os.path.join(drv, 'adrv9104-tx-atten-table.h'))

    for pattern, tname, maxdef in [
            ('RxGainTable_[0-9]*.csv', 'adrv9104_rx_gain_table', 'ADRV9104_RX_GAIN_TABLE_MAX_GAIN_INDEX'),
            ('RxGainTable_GainCompensated_*.csv', 'adrv9104_rx_gain_table_gain_compensated',
             'ADRV9104_RX_GAIN_TABLE_MAX_GAIN_INDEX'),
            ('ORxGainTable_*.csv', 'adrv9104_orx_gain_table', 'ADRV9104_ORX_GAIN_TABLE_MAX_GAIN_INDEX')]:
        path = find_csv(gt, pattern)
        print(f'{os.path.basename(path)} <-> {tname}')
        if tname not in rxt:
            check(False, f'{tname} not found in header')
            continue
        idx = check_table(path, read_csv(path), rxt[tname], 'Gain Index', rx_expected)
        check(idx[-1] == rxd.get(maxdef), f'csv last index {idx[-1]} == {maxdef} ({rxd.get(maxdef)})')

    path = find_csv(gt, 'TxAttenTable_*.csv')
    print(f'{os.path.basename(path)} <-> adrv9104_tx_atten_table')
    if 'adrv9104_tx_atten_table' not in txt:
        check(False, 'adrv9104_tx_atten_table not found in header')
    else:
        idx = check_table(path, read_csv(path), txt['adrv9104_tx_atten_table'], 'Tx Atten Index',
                          tx_expected)
        mindef = 'ADRV9104_TX_ATTEN_TABLE_MIN_INDEX'
        check(idx[0] == txd.get(mindef), f'csv first index {idx[0]} == {mindef} ({txd.get(mindef)})')

    print('RESULT:', 'headers match the SDK tables' if ok else 'MISMATCH')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
