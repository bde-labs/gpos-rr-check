import os
import subprocess
import tempfile
import unittest

from gpos_rr_check.cli import check_bytes
from gpos_rr_check.hygiene import project_tree_problem


class CheckTests(unittest.TestCase):
    def test_cases(self):
        cases = {
            '': [b'-12.5 100.25 30\n', b'gPoS -0 0.0 -0.0\n', b'GPOS\t-12.5\t100.25\t30\n', b'GPOS "-12.5" "100.25" "30"\n', b'GPOS \\04512.5 100.25 30\n', b'0090.000 -180 00180.000\n', b'-90.0 180.0 0\n', b'0 0 -999999\n', b'0 0 ' + b'9' * 255 + b'\n', b'  GPOS   1   2   3  \n', b'1 2 3', b'GPOS ' + b' '.join([b'"' + b'\\048' * 255 + b'"'] * 3) + b'\n', b'GPOS -32.6882 116.8652 10.0\n', b'0 116 0\n', b'1 2 3' + b' ' * 4091],
            'bad-shape': [b'', b' \t \n', b'A\n', b'1 2\n', b'GPOS 1 2 3 4\n', b'GPOS 1 2\n', b'GPOS GPOS GPOS\n', b'1 2 3 4\n', b'"GPOS" 1 2 3\n', b'GPOS. 1 2 3\n', b'G\\POS 1 2 3\n', b'GPOS 0 0 1(2)\n', b'GPOS 0 0 1;2\n', b'GPOS 0 0 1\\(2)\n', b'GPOS 0 0 1\\;2\n', b'GPOS 0 0 1 ; note\n', b'1 2 3' + bytes([13, 10]), b'1 2 3\n\n', b'1 2 3\n ', b'1 2 3' + bytes([11]), b'0 0 0' + bytes([0]), b'1,0 2 3\n', bytes([0xef, 0xbc, 0x91]) + b' 0 0\n', b'"1\n2" 3 4\n', b' ' * 4096],
            'too-big': [b'A' * 4097],
            'bad-type': [b'FOO 1 2 3\n', b'IN 1 2 3\n', b'A 1 2 3\n'],
            'bad-string': [b'GPOS "1 2 3\n', b'"1"2 3 4\n', b'"1""2" 3\n', b'12"3" 0 0\n', b'"\\256\n'],
            'bad-escape': [b'GPOS \\256 0 0\n', b'\\999 0 0\n', b'0 0 1\\', b'\\12 0 0\n', b'\\12a 0 0\n', b'GPOS ' + b'A' * 255 + b'\\256 0 0\n'],
            'bad-length': [b'GPOS ' + b'0' * 256 + b' 0 0\n', b'GPOS ' + b'0' * 255 + b'\\048 0 0\n', b'0' * 256 + b' \\256 0\n'],
            'bad-number': [b'"gpos" 0 0\n', b'A A A\n', b'GPOS "0" "0" "1(2)"\n', b'GPOS 0 0 "1;2"\n', b'GPOS 0 0 "1\\(2)"\n', b'"" 0 0\n', b'+90 0 0\n', b'1e2 0 0\n', b'.5 0 0\n', b'10. 0 0\n', b'1+0 0 0\n', b'"1_0" 0 0\n', b'" 1" 0 0\n', b'1\\,0 2 3\n', b'GPOS 1\\ 2 3 4\n', b'0 0 \\000', b'GPOS 91 + 0\n', b'GPOS 0 181 +\n', b'GPOS GPOS 1 2\n'],
            'bad-range': [b'GPOS 91 0 0\n', b'-90.0001 0 0\n', b'90.0001 0 0\n', b'0090.0001 0 0\n', b'0 180.0001 0\n', b'0 -180.0001 0\n', b'91 999 0\n', b'9' * 255 + b' 0 0\n', b'116 0 0\n'],
        }
        for code, inputs in cases.items():
            for data in inputs:
                with self.subTest(code=code, data=data):
                    expected = (1, 'error ' + code + '\n') if code else (0, '')
                    self.assertEqual(check_bytes(data), expected)

    def test_cli(self):
        cases = [(['-m', 'gpos_rr_check', 'samples/clean.txt'], 0, ''),
                 (['-m', 'gpos_rr_check', 'samples/bad-range.txt'], 1, 'error bad-range\n'),
                 (['-m', 'gpos_rr_check', 'samples/too-big.txt'], 1, 'error too-big\n'),
                 (['-m', 'gpos_rr_check', 'samples'], 1, 'error unreadable\n'),
                 (['-m', 'gpos_rr_check', 'samples/missing.txt'], 1, 'error unreadable\n'),
                 (['-m', 'gpos_rr_check.cli', 'samples/clean.txt'], 0, ''),
                 (['-c', 'import gpos_rr_check.cli'], 0, ''),
                 (['-m', 'gpos_rr_check', '--help'], 0, 'gpos-rr-check FILE\n'),
                 (['-m', 'gpos_rr_check', '-h'], 0, 'gpos-rr-check FILE\n')]
        for args, code, output in cases:
            with self.subTest(args=args):
                result = subprocess.run(['python3', '-B'] + args, capture_output=True, text=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (code, output, ''))

    def test_help_widths(self):
        for width in ('20', '40', '80'):
            with self.subTest(width=width):
                result = subprocess.run(['python3', '-B', '-m', 'gpos_rr_check', '--help'],
                                        env={'COLUMNS': width}, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(' '.join(result.stdout.split()), 'gpos-rr-check FILE')
                self.assertEqual(result.stderr, '')

    def test_usage(self):
        result = subprocess.run(['python3', '-B', '-c', 'import sys; from gpos_rr_check.cli import main; sys.exit(main(["ok\\nbad", "extra"]))'], capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, '', 'usage: gpos-rr-check FILE\n'))

    def test_project_tree_is_clean(self):
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        self.assertIsNone(project_tree_problem(root))

    def test_git_directory_nul_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            git_dir = os.path.join(tmp, '.git')
            os.mkdir(git_dir)
            with open(os.path.join(git_dir, 'index'), 'wb') as index:
                index.write(b'\0')
            with open(os.path.join(tmp, 'README.md'), 'w', encoding='utf-8') as readme:
                readme.write('ok\n')
            self.assertIsNone(project_tree_problem(tmp))

    def test_git_file_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, '.git'), 'w', encoding='utf-8') as gitfile:
                gitfile.write('gitdir: ../other\n')
            with open(os.path.join(tmp, 'README.md'), 'w', encoding='utf-8') as readme:
                readme.write('ok\n')
            self.assertIsNone(project_tree_problem(tmp))

    def test_project_file_nul_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, 'bad.txt'), 'wb') as bad:
                bad.write(b'a\0b')
            self.assertEqual(project_tree_problem(tmp), 'NUL in: bad.txt')

    def test_git_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, 'outside')
            os.mkdir(target)
            os.symlink(target, os.path.join(tmp, '.git'), target_is_directory=True)
            self.assertEqual(project_tree_problem(tmp), 'forbidden artifact: .git')


if __name__ == '__main__':
    unittest.main()
