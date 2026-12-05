from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional
from . import analyze
from .reader import InputError

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description='Check pitch-level CSV files offline.')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('files', nargs='+')
    args = parser.parse_args(argv)
    results = []
    for path in args.files:
        try:
            try:
                raw = Path(path).read_bytes()
            except OSError as e:
                raise InputError('unreadable file ({})'.format(e))
            results.append(analyze(raw, path))
        except InputError as e:
            print('{}: {}'.format(path, e), file=sys.stderr)
            return 2
    code = int(any(r['counts']['error'] for r in results))
    if args.json:
        print(json.dumps(dict(files=results, exit_code=code), indent=2))
    else:
        for r in results:
            for f in r['findings']:
                print('{}:{} {} {}: {}'.format(r['file'], f['row'], f['check'], f['severity'], f['message']))
            c = r['counts']
            print('summary {}: rows={} tracked={} automatic_ball={} layout={} zone_plane={} seasons={} errors={} warnings={} infos={}'.format(r['file'], r['row_count'], r['tracked_pitches'], r['automatic_ball_rows'], r['layout'], r['zone_plane'], ','.join(map(str,r['seasons'])) or 'none', c['error'], c['warning'], c['info']))
    return code

if __name__ == '__main__':
    sys.exit(main())
