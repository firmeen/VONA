"""Exercise inventory validation with synthetic responses only."""
import secrets
import socket
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from api.services.telephony.base import ProviderPhoneNumberLookupError
from api.services.telephony.providers.twilio.provider import TwilioProvider


class LookupTests(unittest.IsolatedAsyncioTestCase):
    number = "+12025550123"

    def setUp(self):
        self.provider = TwilioProvider({
            "account_sid": secrets.token_hex(16),
            "auth_token": secrets.token_hex(16),
        })
        mock_session = patch("aiohttp.ClientSession")
        self.addCleanup(mock_session.stop)
        self.client = mock_session.start().return_value.__aenter__.return_value
        self.client.get = MagicMock()
        self.response = self.client.get.return_value.__aenter__.return_value
        self.response.status = 200
        self.response.json = AsyncMock()

    async def validate(self):
        return await self.provider.validate_phone_number(self.number)

    async def test_ownership(self):
        self.response.json.return_value = {"incoming_phone_numbers": []}
        result = await self.validate()
        self.assertFalse(result.ok)
        self.assertIn("not owned", result.message)
        self.assertNotIn(self.provider.account_sid, result.message)
        self.assertNotIn(self.number, result.message)

    async def test_matching_number(self):
        self.response.json.return_value = {
            "incoming_phone_numbers": [{"phone_number": self.number, "sid": "example"}]
        }
        self.assertTrue((await self.validate()).ok)
        self.assertFalse(self.client.get.call_args.kwargs["allow_redirects"])

    async def test_non_voice(self):
        self.response.json.return_value = {"incoming_phone_numbers": [
            {"phone_number": self.number, "sid": "example", "capabilities": {"voice": False}}
        ]}
        with self.assertRaisesRegex(ProviderPhoneNumberLookupError, "Unsupported number type"):
            await self.validate()

    async def test_bad_number(self):
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            await self.provider.validate_phone_number("+123")
        self.client.get.assert_not_called()

    async def test_transport(self):
        for error, expected in [(socket.gaierror(), "DNS"), (TimeoutError(), "connection"),
                                (ConnectionRefusedError(), "connection")]:
            with self.subTest(expected=expected):
                self.client.get.side_effect = error
                with self.assertRaisesRegex(ProviderPhoneNumberLookupError, expected):
                    await self.validate()

    async def test_provider_errors(self):
        for status, expected in [(401, "Authentication"), (403, "permission"),
                                 (429, "Rate limit"), (500, "Provider request")]:
            self.response.status = status
            with self.assertRaisesRegex(ProviderPhoneNumberLookupError, expected) as error:
                await self.validate()
            self.assertEqual(error.exception.status_code, status)
        self.response.text.assert_not_called()

    async def test_malformed_response(self):
        self.response.json.return_value = {}
        with self.assertRaisesRegex(ProviderPhoneNumberLookupError, "Unexpected"):
            await self.validate()


if __name__ == "__main__":
    unittest.main(verbosity=2)
