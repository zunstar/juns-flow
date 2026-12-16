import unittest
from unittest.mock import patch
from juns_platform import supported, require_platform

class PlatformTests(unittest.TestCase):
    def test_matrix(self):
        for build in ('27', '27.0', '27.2.1'):
            self.assertTrue(supported('darwin', build))
        for build in ('26.7.4', '28', '27 beta', ''):
            self.assertFalse(supported('darwin', build))
        for build in ('26300', '26300.12345'):
            self.assertTrue(supported('win32', build, '26H2', 'Client'))
        for args in [('28000','26H1','Client'), ('26300','26H2','Server'), ('26200','25H2','Client'), ('26300','26H1','Client')]:
            self.assertFalse(supported('win32', *args))
        self.assertFalse(supported('linux', '27'))

    def test_unreadable(self):
        with patch('sys.platform','darwin'), patch('subprocess.check_output',side_effect=OSError):
            with self.assertRaises(SystemExit):
                require_platform()
