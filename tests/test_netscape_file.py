"""Check Netscape file compatibility with synthetic data only."""

from unittest import TestCase
from unittest.mock import patch

from locationsharinglib import InvalidCookies, Service
from locationsharinglib.locationsharinglibexceptions import InvalidCookieFile


@patch('locationsharinglib.locationsharinglib.VALID_COOKIE_NAMES', {'example'})
class TestNetscapeFile(TestCase):
    """Test local parsing without opening a network connection."""

    header = '# Netscape HTTP Cookie File\n\n# ordinary comment\n'
    entry = '.example.org\tTRUE\t/maps\tTRUE\t0\texample\tplaceholder'

    def test_http_only(self):
        """Keep the domain, scope and security attributes of a marked entry."""
        data = self.header + '#HttpOnly_' + self.entry
        with Service._get_session_from_cookie_file(data) as session:
            cookie, = session.cookies
            self.assertEqual(cookie.domain, '.example.org')
            self.assertEqual(cookie.path, '/maps')
            self.assertTrue(cookie.has_nonstandard_attr('HTTPOnly'))
            self.assertTrue(cookie.secure)
            self.assertIsNone(cookie.expires)

    def test_unmarked(self):
        """Treat unmarked entries as before, including headerless input."""
        for data in (self.entry, self.header + self.entry, self.entry.replace('\t', ' ')):
            with Service._get_session_from_cookie_file(data) as session:
                self.assertEqual(session.cookies.get('example'), 'placeholder')

    def test_invalid_file(self):
        """Report malformed records without including their contents."""
        with self.assertRaises(InvalidCookieFile) as caught:
            Service._get_session_from_cookie_file(self.header + 'malformed placeholder')
        self.assertNotIn('placeholder', str(caught.exception))

    def test_tab_separated_fields(self):
        """Preserve spaces in values and retain session entries with blank expiry."""
        entry = self.entry.replace('\t0\t', '\t\t').replace('placeholder', 'two words')
        with Service._get_session_from_cookie_file(self.header + entry) as session:
            cookie, = session.cookies
            self.assertEqual(cookie.value, 'two words')
            self.assertFalse(cookie.has_nonstandard_attr('HTTPOnly'))
            self.assertIsNone(cookie.expires)

    def test_expired(self):
        """Expired entries and comments cannot satisfy the local validation."""
        data = self.header + '# ' + self.entry + '\n' + self.entry.replace('\t0\t', '\t1\t')
        with self.assertRaises(InvalidCookies):
            Service._get_session_from_cookie_file(data)
