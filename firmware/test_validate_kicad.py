"""Regression tests for validate_kicad.sh failure handling.

Run manually: python3 firmware/test_validate_kicad.py
Requires the KiCad CLI (tests that need it are skipped otherwise). Each case
writes to a temporary output directory and never touches kicad_checks/ or the
project files. Fake CLIs wrap the real one to simulate refill/save failures,
a CLI without refill support, a missing CLI and an interrupted run.
"""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'validate_kicad.sh'
APP_CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
REAL_CLI = shutil.which('kicad-cli') or (APP_CLI if os.access(APP_CLI, os.X_OK) else None)

# Drop --save-board so KiCad writes its report but leaves the board unchanged.
SAVE_SKIPPED = '''#!/bin/bash
args=(); save=0
for a in "$@"; do if [ "$a" = --save-board ]; then save=1; else args+=("$a"); fi; done
if [ $save = 1 ]; then "{real}" "${{args[@]}}"; exit {code}; fi
exec "{real}" "$@"
'''
NO_REFILL = '''#!/bin/bash
if [ "$1 $2 $3" = "pcb drc --help" ]; then "{real}" pcb drc --help 2>&1 | grep -v -E 'refill-zones|save-board'; exit 0; fi
exec "{real}" "$@"
'''
# Run the real ERC, then rewrite its report to show one error while exiting 0.
ERC_REPORT_NONZERO = '''#!/bin/bash
if [ "$1 $2" = "sch erc" ]; then
  out=; prev=
  for a in "$@"; do [ "$prev" = --output ] && out=$a; prev=$a; done
  "{real}" "$@"
  python3 -c "import sys; p=sys.argv[1]; t=open(p).read(); open(p,'w').write(t.replace('ERC messages: 0  Errors 0', 'ERC messages: 1  Errors 1'))" "$out"
  exit 0
fi
exec "{real}" "$@"
'''
INTERRUPT = '''#!/bin/bash
if [ "$1 $2" = "sch erc" ]; then kill -TERM $PPID; exit 1; fi
exec "{real}" "$@"
'''


class ValidatorFailures(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='loraflex-validator-test.'))
        self.out = self.tmp / 'out'
        self.before = {p: (ROOT / p).read_bytes() for p in ('LoRaFlex.kicad_pcb', 'LoRaFlex.kicad_sch')}

    def tearDown(self):
        for p, data in self.before.items():
            self.assertEqual((ROOT / p).read_bytes(), data, f'{p} was modified')
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fake(self, template, **kw):
        path = self.tmp / 'fake-kicad-cli'
        path.write_text(template.format(real=REAL_CLI, **kw))
        path.chmod(path.stat().st_mode | stat.S_IEXEC)
        return str(path)

    def run_validator(self, cli):
        env = dict(os.environ, KICAD_CLI=cli, VALIDATE_OUT=str(self.out), VALIDATE_TMPDIR=str(self.tmp))
        r = subprocess.run(['bash', str(SCRIPT)], cwd=ROOT, env=env, capture_output=True, text=True)
        latest = (self.out / 'LATEST.txt').read_text() if (self.out / 'LATEST.txt').exists() else ''
        runs = sorted(self.out.glob('run-*/summary.txt'))
        summary = runs[-1].read_text() if runs else ''
        return r.returncode, latest, summary

    def test_missing_cli_invalidates_previous_pass(self):
        self.out.mkdir(parents=True)
        (self.out / 'LATEST.txt').write_text('PASS: an earlier run\n')
        code, latest, _ = self.run_validator(str(self.tmp / 'no-such-kicad-cli'))
        self.assertEqual(code, 127)
        self.assertTrue(latest.startswith('NOT RUN'), latest)

    @unittest.skipUnless(REAL_CLI, 'KiCad CLI not available')
    def test_normal_run_passes(self):
        code, latest, summary = self.run_validator(REAL_CLI)
        self.assertEqual(code, 0, summary)
        self.assertTrue(latest.startswith('PASS'), latest)
        self.assertIn('PASS  native: copper fill matches a fresh refill', summary)

    @unittest.skipUnless(REAL_CLI, 'KiCad CLI not available')
    def test_save_failure_after_report_fails(self):
        code, latest, summary = self.run_validator(self.fake(SAVE_SKIPPED, code=1))
        self.assertEqual(code, 1)
        self.assertIn('FAIL  native: zone refill and save of temporary copy', summary)
        self.assertNotIn('copper fill matches', summary)
        self.assertTrue(latest.startswith('FAIL'), latest)

    @unittest.skipUnless(REAL_CLI, 'KiCad CLI not available')
    def test_save_silently_skipped_fails(self):
        code, _, summary = self.run_validator(self.fake(SAVE_SKIPPED, code=0))
        self.assertEqual(code, 1)
        self.assertIn('FAIL  native: zone refill and save of temporary copy', summary)

    @unittest.skipUnless(REAL_CLI, 'KiCad CLI not available')
    def test_cli_without_refill_is_release_blocking(self):
        code, _, summary = self.run_validator(self.fake(NO_REFILL))
        self.assertEqual(code, 1)
        self.assertIn('UNVERIFIED', summary)

    @unittest.skipUnless(REAL_CLI, 'KiCad CLI not available')
    def test_nonzero_report_count_fails_despite_zero_exit(self):
        code, _, summary = self.run_validator(self.fake(ERC_REPORT_NONZERO))
        self.assertEqual(code, 1)
        self.assertIn('FAIL  native: ERC report shows zero messages', summary)

    @unittest.skipUnless(REAL_CLI, 'KiCad CLI not available')
    def test_interrupted_run_is_incomplete(self):
        code, latest, summary = self.run_validator(self.fake(INTERRUPT))
        self.assertEqual(code, 130)
        self.assertTrue(latest.startswith('INCOMPLETE'), latest)
        self.assertIn('RESULT: INCOMPLETE', summary)


if __name__ == '__main__':
    unittest.main(verbosity=2)
