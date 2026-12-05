from __future__ import annotations
import contextlib
import csv
import io
import json
import unittest
from decimal import Decimal
from pathlib import Path
from statcast_csv_check import analyze
from statcast_csv_check.catalog import CATALOG
from statcast_csv_check.reader import InputError
from statcast_csv_check.__main__ import main
from statcast_csv_check.rules_zone_plane import classify, classify_ratios

BASE = ['pitch_type','game_pk','at_bat_number','pitch_number']
def make(columns, rows):
    out = io.StringIO(newline='')
    w = csv.writer(out, lineterminator='\n')
    w.writerow(columns)
    w.writerows(rows)
    return out.getvalue().encode()
def check(extra, rows):
    return analyze(make(BASE + extra, [['FF','1','1',str(i+1)] + r for i,r in enumerate(rows)]))
def messages(result):
    return [f['message'] for f in result['findings']]
def cli(args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(args)
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()

class Tests(unittest.TestCase):
    def test_catalog_counts_and_sets(self):
        c = CATALOG
        self.assertEqual(len(set(c['columns_119'])),119)
        self.assertEqual(len(c['required']),4)
        self.assertEqual(len(c['undocumented_real']),9)
        self.assertTrue(set(c['undocumented_real']) <= set(c['columns_119']))
        self.assertEqual(len(c['documented_only']),5)
        self.assertFalse(set(c['documented_only']) & set(c['columns_119']))
    def test_sample_good_2026(self):
        r = analyze(Path('samples/good-2026.csv').read_bytes())
        self.assertEqual((r['bom'],r['layout'],r['row_count'],r['tracked_pitches'],r['automatic_ball_rows'],r['zone_plane'],r['seasons']), (True,'statcast-search-119',22,21,1,'abs-2026',[2026]))
        self.assertEqual(r['counts'],dict(error=0,warning=0,info=2))
        self.assertEqual(set(r['undocumented_columns_present']),set(CATALOG['undocumented_real']))
    def test_sample_good_2025(self):
        r = analyze(Path('samples/good-2025.csv').read_bytes())
        self.assertEqual((r['bom'],r['layout'],r['row_count'],r['tracked_pitches'],r['automatic_ball_rows'],r['zone_plane'],r['seasons']), (True,'statcast-search-119',21,21,0,'operator-pre-2026',[2025]))
        self.assertEqual(r['counts'],dict(error=0,warning=0,info=1))
    def test_fatal_inputs_empty_encoding_nul_and_malformed_csv(self):
        for raw in (b'',b'\xef\xbb\xbf',b' \n',b'\xff',b'\x00',b'"bad"quote'):
            with self.subTest(raw=raw), self.assertRaises(InputError): analyze(raw)
    def test_fatal_inputs_missing_each_required_column(self):
        for c in BASE:
            with self.subTest(c=c), self.assertRaisesRegex(InputError,c): analyze(make([x for x in BASE if x != c],[]))
    def test_cli_missing_args_unknown_flag_and_unreadable_file(self):
        for args in ([],['--unknown','x'],['nonexistent.csv']):
            code,out,err = cli(args)
            self.assertEqual((code,out),(2,'')); self.assertTrue(err)
    def test_header_only_csv_exits_0(self):
        r=analyze(make(BASE,[]))
        self.assertEqual((r['row_count'],r['layout'],r['zone_plane'],r['seasons']), (0,'statcast-search-subset','insufficient-rows',[]))
    def test_columns_duplicate_doc_only_unknown_and_width_mismatch(self):
        cols=BASE+['game_pk']+CATALOG['documented_only']+['mystery']
        r=analyze(make(cols,[['FF','1','1','1','0']+['']*6,['bad'],['']*20]))
        self.assertEqual(r['layout'],'statcast-search-nonstandard')
        self.assertEqual(r['counts']['error'],3); self.assertEqual(r['counts']['warning'],6)
        self.assertTrue(any('duplicate header' in m for m in messages(r)))
    def test_keys_and_ranges_required_key_and_duplicate_errors(self):
        rows=[['FF',v,'1','1'] for v in ('','0','-1','x','1\n')]+[['FF','1','1','1']]*2
        r=analyze(make(BASE,rows))
        self.assertEqual(r['counts']['error'],6)
        self.assertIn('first seen at row 6',messages(r)[-1])
        for col in (2,3):
            for v in ('','0','-1','x','1\n'):
                row=['FF','1','1','1']; row[col]=v
                self.assertEqual(analyze(make(BASE,[row]))['counts']['error'],1)
        long_one = '0' * 4301 + '1'
        long_number = '9' * 4301
        r = analyze(make(BASE, [['FF', long_one, '1', '1'], ['FF', '1', '1', '1'],
                                ['FF', long_number, '1', '1'], ['FF', long_number, '1', '1'],
                                ['FF', '-' + long_number, '1', '1']]))
        self.assertEqual(r['counts']['error'], 3)
        self.assertIn('duplicate pitch key (1, 1, 1) first seen at row 1', messages(r))
        self.assertIn('duplicate pitch key (' + long_number + ', 1, 1) first seen at row 3', messages(r))
        self.assertIn('game_pk=-' + long_number + ' must be at least 1', messages(r))
    def test_keys_and_ranges_enum_date_year_and_fail_closed_numeric_errors(self):
        cols=['balls','strikes','outs_when_up','type','inning_topbot','stand','p_throws','zone','game_date','game_year','plate_x','plate_z','release_speed','launch_angle','launch_speed','sz_top','sz_bot']
        r=check(cols,[['4','3','3','Z','Mid','S','B','10','2026-02-30','26','NA','null','NaN','inf','1e-99999999','0','-1'],['','','','','','','','','2026-01-01','2025','','','','','','2','2']])
        self.assertGreaterEqual(r['counts']['error'],18)
    def test_keys_and_ranges_plausibility_warnings(self):
        r=check(['plate_z','release_speed','launch_angle'],[['-3','39','-91'],['14','111','91']])
        self.assertEqual(r['counts']['warning'],6); self.assertEqual(r['counts']['error'],0)
    def test_play_fields_errors_foul_ball_and_automatic_ball(self):
        r=check(['type','hc_x','hc_y','launch_speed','launch_angle','description','plate_x'],[['B','1','2','3','4','',''],['S','','','3','4','',''],['B','','','','','automatic_ball','1'],['','','','','','automatic_ball','']])
        self.assertEqual(r['counts']['error'],3); self.assertEqual(r['tracked_pitches'],2); self.assertEqual(r['automatic_ball_rows'],2)
    def test_zone_plane_row_geometry_errors_and_warnings(self):
        r=check(['zone','plate_x','plate_z','sz_top','sz_bot'],[['5','1.5','4','3','1'],['5','0','0.5','3','1'],['11','0.7','2','3','1'],['11','0.708','2','3','1']])
        self.assertEqual(r['counts']['error'],3); self.assertEqual(r['counts']['warning'],1)
        r=check(['zone','plate_x','plate_z','sz_top','sz_bot'],[
            ['5','-0.90000000000000000000000000001','2','3','1'],
            ['5','0.9','2','3','1'],
            ['11','-0.70799999999999999999999999999','2','3','1'],
            ['11','0.708','2','3','1'],
        ])
        self.assertEqual(r['counts']['error'],1); self.assertEqual(r['counts']['warning'],1)
        self.assertIn('zone 5 has abs(plate_x)=0.90000000000000000000000000001 exceeding 0.9 feet', messages(r))
        self.assertIn('zone 11 lies strictly inside strike-zone rectangle (abs(plate_x)=0.70799999999999999999999999999 < 0.708, sz_bot < plate_z < sz_top)', messages(r))
    def test_zone_plane_season_labels_mismatches_and_mixed(self):
        a=[(i,Decimal('0.5047'),2026) for i in range(1,21)]
        b=[(i+20,Decimal('0.4') if i%2 else Decimal('0.55'),2025) for i in range(1,21)]
        self.assertEqual(classify(a[:19])[0],'insufficient-rows')
        self.assertEqual(classify_ratios([Decimal('0.45')]*20),'ambiguous')
        self.assertEqual(classify(a+b)[0],'mixed')
        self.assertEqual(classify([(i,v,2026) for i,v,_ in a+b])[0],'mixed')
        rows = [['3.5000', '1.7665', '2026', ''] for _ in range(10)]
        rows += [['', '', '2026', 'automatic_ball']]
        rows += [['3.5000', '1.7665', '2026', ''] for _ in range(10)]
        rows += [['4', '1.6' if i % 2 else '2.2', '2026', ''] for i in range(20)]
        r = check(['sz_top', 'sz_bot', 'game_year', 'description'], rows)
        self.assertEqual(r['zone_plane'], 'mixed')
        self.assertEqual(r['automatic_ball_rows'], 1)
        self.assertIn('mixed strike-zone definitions: abs-2026 (rows 1-10, 12-21); operator-pre-2026 (rows 22-41)', messages(r))
        self.assertTrue(classify([(i,v,2025) for i,v,_ in a])[1])
        self.assertTrue(classify([(i,v,2026) for i,v,_ in b])[1])
        self.assertEqual(classify(b+[(i,Decimal('0.45'),2026) for i in range(1,21)])[0],'ambiguous')
        mixed_2026 = [(i, v, 2026) for i, v, _ in a + b]
        label, msgs = classify(mixed_2026 + [(41, Decimal('0.5047'), 2027)])
        self.assertEqual(label, 'mixed')
        self.assertEqual(msgs, ['mixed strike-zone definitions: abs-2026 (rows 1-20); operator-pre-2026 (rows 21-40)'])
        label2, msgs2 = classify(mixed_2026 + [(i + 40, Decimal('0.4') if i % 2 else Decimal('0.55'), 2025) for i in range(1, 21)])
        self.assertEqual(label2, 'mixed')
        self.assertEqual(msgs2, ['mixed strike-zone definitions: abs-2026 (rows 1-20); operator-pre-2026 (rows 21-60)'])
        small_multi_year = [(i, Decimal('0.5047'), 2024 if i <= 10 else 2025) for i in range(1, 21)] + [(i + 20, Decimal('0.4') if i % 2 else Decimal('0.55'), 2026 if i <= 10 else 2027) for i in range(1, 21)]
        label3, msgs3 = classify(small_multi_year)
        self.assertEqual(label3, 'mixed')
        self.assertEqual(msgs3, ['mixed strike-zone definitions: abs-2026 (rows 1-20); operator-pre-2026 (rows 21-40)'])
        small_seasons_with_unyeared = [(i, Decimal('0.5047'), 2024 if i <= 10 else 2025) for i in range(1, 21)] + [(i + 20, Decimal('0.4') if i % 2 else Decimal('0.55'), None) for i in range(1, 21)]
        label4, msgs4 = classify(small_seasons_with_unyeared)
        self.assertEqual(label4, 'mixed')
        self.assertEqual(msgs4, ['mixed strike-zone definitions: abs-2026 (rows 1-20); operator-pre-2026 (rows 21-40)'])
    def test_cli_text_json_and_multi_file_exit_codes(self):
        good=['samples/good-2026.csv','samples/good-2025.csv']
        code,out,err=cli(good); self.assertEqual((code,err),(0,'')); self.assertIn('rows=22 tracked=21',out)
        code,out,err=cli(['--json']+good); self.assertEqual(code,0); self.assertEqual(json.loads(out)['files'][0]['zone_plane'],'abs-2026')
        self.assertEqual(cli(['samples/bad-mixed-errors.csv'])[0],1)
        for sample, expected_code in (('good-2026', 0), ('good-2025', 0), ('bad-mixed-errors', 1), ('bad-missing-header', 2)):
            code, out, err = cli(['samples/' + sample + '.csv'])
            self.assertEqual(code, expected_code)
            self.assertEqual(err if code == 2 else out, Path('tests/' + sample + '.txt').read_text())
        code, out, err = cli(['--json', good[0]])
        self.assertEqual(out, Path('tests/good-2026.json').read_text())
        for bad in ('nonexistent.csv','samples/bad-missing-header.csv'):
            code,out,err=cli([good[0],bad]); self.assertEqual((code,out),(2,'')); self.assertTrue(err)

if __name__ == '__main__': unittest.main()
