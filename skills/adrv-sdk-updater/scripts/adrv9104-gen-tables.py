#!/usr/bin/env python3
"""Regenerate the adrv9104 gain/atten table headers from the SDK CSVs.

Usage: adrv9104-gen-tables.py <driver-dir> <sdk-gain-tables-dir>

<driver-dir> is drivers/iio/trx-rf/adrv9104 and <sdk-gain-tables-dir> is
pkg/prototype/resources/Adi.Adrv910x.GainTables/public. The license and
copyright block of the existing headers is kept; everything from the first
ADRV9104_ define on is regenerated.
"""
import csv
import glob
import os
import sys


def find_csv(gt, pattern):
    files = sorted(glob.glob(os.path.join(gt, pattern)))
    if len(files) != 1:
        sys.exit(f'expected exactly one {pattern} in {gt}, found {files}')
    return files[0]


def read_csv(path):
    with open(path, newline='') as f:
        r = csv.reader(f)
        hdr = [h.strip() for h in next(r)]
        rows = [[int(c) for c in row] for row in r if row]
    return [dict(zip(hdr, row)) for row in rows]


def contiguous(rows, key, path):
    idx = [r[key] for r in rows]
    if idx != list(range(idx[0], idx[0] + len(idx))):
        sys.exit(f'{path}: "{key}" is not contiguous')
    return idx[0], idx[-1]


def rx_row(r):
    # Same column mapping as adi_adrv9001_Utilities_RxGainTable_Load()
    fields = [('rxFeGain', r['FE Control Word'], True),
              ('extControl', r['Ext Control'], False),
              ('adcTiaGain', (r['ADC Control'] << 1) | r['TIA Control'], False),
              ('digGain', r['Digital Gain'], True),
              ('phaseOffset', r['Phase Offset'], False)]
    return '\t{ ' + ', '.join(f'.{n} = {v}' for n, v, always in fields if always or v) + ' },'


def tx_row(r):
    return f"\t{{ .txAttenHp = {r['Tx Atten Hp']}, .txAttenMult = {r['Tx Atten Mult']} }},"


def table(ctype, name, lines):
    return [f'static const {ctype} {name}[] = {{', *lines, '};', '']


def write(path, guard, body):
    with open(path) as f:
        old = f.read().split('\n')
    start = next(i for i, ln in enumerate(old) if ln.startswith('#define ADRV9104_'))
    out = old[:start] + body + [f'#endif /* {guard} */', '']
    with open(path, 'w') as f:
        f.write('\n'.join(out))


def main():
    drv, gt = sys.argv[1], sys.argv[2]

    rx_path = find_csv(gt, 'RxGainTable_[0-9]*.csv')
    rxc_path = find_csv(gt, 'RxGainTable_GainCompensated_*.csv')
    orx_path = find_csv(gt, 'ORxGainTable_*.csv')
    tx_path = find_csv(gt, 'TxAttenTable_*.csv')

    rx, rxc, orx, tx = (read_csv(p) for p in (rx_path, rxc_path, orx_path, tx_path))
    rx_range = contiguous(rx, 'Gain Index', rx_path)
    if contiguous(rxc, 'Gain Index', rxc_path) != rx_range:
        sys.exit('RX and gain compensated RX tables cover different gain indexes')
    orx_range = contiguous(orx, 'Gain Index', orx_path)
    tx_range = contiguous(tx, 'Tx Atten Index', tx_path)

    ctype = 'adi_adrv910x_RxGainTableRow_t'
    write(os.path.join(drv, 'adrv9104-rx-gain-table.h'), '_ADRV9104_RX_GAIN_TABLE_H_',
          [f'#define ADRV9104_RX_GAIN_TABLE_MAX_GAIN_INDEX {rx_range[1]}',
           f'#define ADRV9104_ORX_GAIN_TABLE_MAX_GAIN_INDEX {orx_range[1]}', '',
           *table(ctype, 'adrv9104_rx_gain_table', [rx_row(r) for r in rx]),
           *table(ctype, 'adrv9104_rx_gain_table_gain_compensated', [rx_row(r) for r in rxc]),
           *table(ctype, 'adrv9104_orx_gain_table', [rx_row(r) for r in orx])])

    write(os.path.join(drv, 'adrv9104-tx-atten-table.h'), '_ADRV9104_TX_ATTEN_TABLE_H_',
          [f'#define ADRV9104_TX_ATTEN_TABLE_MIN_INDEX {tx_range[0]}', '',
           *table('adi_adrv910x_TxAttenTableRow_t', 'adrv9104_tx_atten_table',
                  [tx_row(r) for r in tx])])

    for p in (rx_path, rxc_path, orx_path, tx_path):
        print('used', os.path.basename(p))


if __name__ == '__main__':
    main()
