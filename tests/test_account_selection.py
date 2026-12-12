"""Regression tests for account selection on Maps queries."""

from unittest import TestCase
from unittest.mock import Mock, patch

from locationsharinglib import InvalidCookies, Service


class TestAccountSelection(TestCase):
    """Check both requests without contacting Google."""

    def check_requests(self, expected, **kwargs):
        """Check the account selector used during validation and polling."""
        session = Mock()
        session.get.return_value.text = ")]}'\n[[],null,null,null,null,null,null]"
        with patch.object(Service, '_get_authenticated_session', return_value=session):
            service = Service(**kwargs)
            self.assertEqual(service.get_shared_people(), [])
        self.assertEqual(session.get.call_count, 2)
        for call in session.get.call_args_list:
            self.assertEqual(call.kwargs['params']['authuser'], expected)
            self.assertTrue(call.kwargs['verify'])
        return service

    def test_explicit_account(self):
        """Each service uses its own recipient address."""
        for account in ('first+maps@example.org', 'second@example.org'):
            self.check_requests(account, authenticating_account=account)

    def test_default_account(self):
        """Omitting the account keeps the legacy selector and display name."""
        self.assertEqual(self.check_requests(2).email, 'unknown@gmail.com')
        self.assertEqual(self.check_requests(2, authenticating_account='local').email, 'local')

    def test_rejected_session(self):
        """A rejected account must not silently fall back to another one."""
        session = Mock()
        session.get.return_value.text = ")]}'\n[[],null,null,null,null,null,\"GgA=\"]"
        with patch.object(Service, '_get_authenticated_session', return_value=session):
            with self.assertRaises(InvalidCookies):
                Service(authenticating_account='first@example.org')
        session.get.assert_called_once()
