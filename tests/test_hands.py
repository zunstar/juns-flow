"""Exercise the registered tools without Chrome, MCP dependencies or OS registration."""
import unittest
from unittest.mock import AsyncMock, call, patch

with patch("juns_platform.require_platform"):
    import hands


LABS = {"tab": 1, "site": "https://labs.google", "scope": "flow"}
FLOW = {"tab": 2, "site": "https://flow.google.com", "scope": "web"}
LIST = call("browser", "tabs")


class FlowHands(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        def register(fn):
            setattr(self, fn.__name__, fn)
            return fn
        self.tool = lambda: register
        hands.attach(self)
        self.send = self.enterContext(patch("browser_client.request_async", new_callable=AsyncMock))

    async def test_list_filters_origin_and_scope_and_omits_extra_data(self):
        self.send.return_value = {"tabs": [
            LABS, dict(FLOW, title="hidden"),
            dict(LABS, tab=3, scope="web"),
            dict(FLOW, tab=4, site="https://flow.google.com.example.org"),
            dict(FLOW, tab=5, site="https://flow.google.com:8443"),
            dict(FLOW, tab=6, scope="music"),
        ]}
        self.assertEqual(await self.flow_tabs(), {"tabs": [
            {"tab": 1, "site": LABS["site"]}, {"tab": 2, "site": FLOW["site"]},
        ]})
        self.send.assert_awaited_once_with("browser", "tabs")

    async def test_one_legacy_tab_can_still_omit_id(self):
        self.send.side_effect = [{"tabs": [LABS]}, {"snapshot": "s"}]
        self.assertEqual(await self.flow_inspect(), {"snapshot": "s", "tab": 1})
        self.assertEqual(self.send.await_args_list, [
            LIST, call("flow", "inspect", tab=1, expectedSite=LABS["site"]),
        ])

    async def test_multiple_tabs_require_explicit_id_for_each_action(self):
        self.send.side_effect = [{"tabs": [LABS, FLOW], "siteGuard": True}] * 2 + [{"dispatched": True}, {"tabs": [LABS]}]
        self.assertIn("error", await self.flow_inspect())
        self.assertTrue((await self.flow_fill("s", 3, "hello", tab=2))["dispatched"])
        self.assertIn("error", await self.flow_click("s2", 4, tab=2))
        self.assertEqual(self.send.await_args_list, [
            LIST, LIST, call("browser", "fill", tab=2, expectedSite=FLOW["site"],
                            snapshot="s", index=3, text="hello"), LIST,
        ])

    async def test_unsuccessful_click_is_never_repeated(self):
        self.send.side_effect = [{"tabs": [FLOW], "siteGuard": True}, {"error": "Outcome unknown"}]
        self.assertEqual(await self.flow_click("s", 0), {"error": "Outcome unknown"})
        self.assertEqual(self.send.await_args_list, [
            LIST, call("browser", "click", tab=2, expectedSite=FLOW["site"], snapshot="s", index=0),
        ])

    async def test_old_extension_cannot_inspect_a_generic_tab_without_origin_checks(self):
        self.send.return_value = {"tabs": [FLOW]}
        self.assertIn("0.3.0", (await self.flow_inspect(tab=2))["error"])
        self.send.assert_awaited_once_with("browser", "tabs")

    async def test_invalid_directory_or_tab_fails_closed(self):
        for rows in [[], None, "tabs", [None], [{}], [LABS, LABS], [dict(LABS, tab=True)],
                     [dict(LABS, scope=[])], [dict(LABS, site={})]]:
            with self.subTest(rows=rows):
                self.send.return_value = {"tabs": rows}
                self.assertIn("error", await self.flow_inspect())
        self.send.return_value = {"tabs": [LABS]}
        for tab in [True, -1, 0, 1.0, "1", 2]:
            self.assertIn("error", await self.flow_inspect(tab=tab))
        self.assertTrue(all(entry == LIST for entry in self.send.await_args_list))
