import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from main import Main


class MinecraftStatusTest(unittest.IsolatedAsyncioTestCase):
    async def query(self, command, data):
        with patch("main.aiohttp.ClientSession") as client:
            session = MagicMock()
            client.return_value.__aenter__.return_value = session
            response = session.get.return_value.__aenter__.return_value
            response.status = 200
            response.json = AsyncMock(return_value=data)
            result = await Main.mcs(None, SimpleNamespace(message_str=command))
            return session.get, result.chain[0].text

    async def test_bedrock(self):
        get, text = await self.query(
            "mcs bedrock play.example.org:19132",
            {"online": True, "players": {"online": 2, "max": 10}, "version": "1.21"},
        )
        self.assertEqual(
            get.call_args.args[0],
            "https://api.mcsrvstat.us/bedrock/3/play.example.org:19132",
        )
        self.assertTrue(get.call_args.kwargs["headers"]["User-Agent"])
        self.assertIn("2/10", text)
        self.assertNotIn("无玩家在线", text)

    async def test_bedrock_player_names(self):
        players = {"online": 1, "max": 8, "list": [{"name": "Steve"}]}
        _, text = await self.query(
            "mcs Bedrock play.example.org", {"online": True, "players": players}
        )
        self.assertIn("Steve", text)

    async def test_java_by_default(self):
        get, text = await self.query(
            "mcs bedrock.example.org",
            {"online": True, "players": {"online": 1, "max": 10, "list": ["Alex"]}},
        )
        self.assertEqual(
            get.call_args.args[0], "https://api.mcsrvstat.us/2/bedrock.example.org"
        )
        self.assertIn("Alex", text)

    async def test_missing_bedrock_address(self):
        get, text = await self.query("mcs bedrock", {"online": False})
        get.assert_not_called()
        self.assertIn("服务器地址", text)
