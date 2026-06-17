"""
Feature Flag & Config Manager — Textual TUI
"""
from __future__ import annotations

import json
import threading
from typing import Optional

import httpx
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import (
    Button,
    DataTable,
    Footer,
    Header,
    Input,
    Label,
    ListItem,
    ListView,
    Select,
    Static,
)
from textual.screen import ModalScreen

from tui.api_client import (
    fetch_flags,
    fetch_configs,
    health_check,
    toggle_flag,
    update_rule,
    update_config,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _rule_label(rule_type: str, rule_value: str | None) -> str:
    if rule_type == "everyone":
        return "Everyone"
    if rule_type == "group":
        return f"Group: {rule_value or '—'}"
    if rule_type == "percentage":
        return f"{rule_value or '0'}% rollout"
    return rule_type


def _status_label(enabled: bool) -> str:
    return "● ON " if enabled else "○ OFF"


# ── Rule Editor Modal ─────────────────────────────────────────────────────────

class RuleEditorModal(ModalScreen):
    """
    Modal dialog to edit a flag's targeting rule.

    Layout:
      ┌─────────────────────────────────────┐
      │  Edit rule: <flag_name>             │
      │                                     │
      │  Rule type:  [Select ▼]             │
      │  Rule value: [Input         ]       │
      │                                     │
      │         [Save]  [Cancel]            │
      └─────────────────────────────────────┘
    """

    DEFAULT_CSS = """
    RuleEditorModal {
        align: center middle;
    }
    RuleEditorModal > Vertical {
        width: 60;
        height: auto;
        border: double $primary;
        background: $surface;
        padding: 1 2;
    }
    RuleEditorModal Label.modal-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    RuleEditorModal Label.field-label {
        margin-top: 1;
        color: $text-muted;
    }
    RuleEditorModal Select {
        margin-bottom: 1;
    }
    RuleEditorModal Input {
        margin-bottom: 1;
    }
    RuleEditorModal Horizontal.buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }
    RuleEditorModal Button {
        margin: 0 1;
    }
    """

    def __init__(
        self,
        flag_id: int,
        flag_name: str,
        rule_type: str,
        rule_value: Optional[str],
    ) -> None:
        super().__init__()
        self.flag_id    = flag_id
        self.flag_name  = flag_name
        self._rule_type  = rule_type
        self._rule_value = rule_value or ""

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Label(f"Edit rule: {self.flag_name}", classes="modal-title")

            yield Label("Rule type:", classes="field-label")
            yield Select(
                options=[
                    ("Everyone",          "everyone"),
                    ("Group",             "group"),
                    ("Percentage rollout","percentage"),
                ],
                value=self._rule_type,
                id="rule-type-select",
            )

            yield Label("Rule value (group names or % number):", classes="field-label")
            yield Input(
                value=self._rule_value,
                placeholder="e.g. beta,internal  OR  10",
                id="rule-value-input",
            )

            with Horizontal(classes="buttons"):
                yield Button("Save",   variant="primary", id="save-btn")
                yield Button("Cancel", variant="default", id="cancel-btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel-btn":
            self.dismiss(None)
            return

        rule_type  = str(self.query_one("#rule-type-select", Select).value)
        rule_value = self.query_one("#rule-value-input", Input).value.strip() or None

        # Basic client-side validation before hitting the API
        if rule_type == "group" and not rule_value:
            self.notify("Group rule requires a value (e.g. beta,internal)", severity="error")
            return
        if rule_type == "percentage":
            try:
                pct = float(rule_value or "")
                if not (0 <= pct <= 100):
                    raise ValueError
            except (ValueError, TypeError):
                self.notify("Percentage must be a number between 0 and 100", severity="error")
                return

        self.dismiss({"rule_type": rule_type, "rule_value": rule_value})


# ── Config Editor Modal ───────────────────────────────────────────────────────

class ConfigEditorModal(ModalScreen):
    """
    Modal dialog to edit a remote config variable's value.

    Layout:
      ┌─────────────────────────────────────┐
      │  Edit config: <key>                 │
      │                                     │
      │  Value:      [Input         ]       │
      │  Value type: [Select ▼]             │
      │                                     │
      │         [Save]  [Cancel]            │
      └─────────────────────────────────────┘
    """

    DEFAULT_CSS = """
    ConfigEditorModal {
        align: center middle;
    }
    ConfigEditorModal > Vertical {
        width: 60;
        height: auto;
        border: double $primary;
        background: $surface;
        padding: 1 2;
    }
    ConfigEditorModal Label.modal-title {
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }
    ConfigEditorModal Label.field-label {
        margin-top: 1;
        color: $text-muted;
    }
    ConfigEditorModal Input {
        margin-bottom: 1;
    }
    ConfigEditorModal Select {
        margin-bottom: 1;
    }
    ConfigEditorModal Horizontal.buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }
    ConfigEditorModal Button {
        margin: 0 1;
    }
    """

    def __init__(self, key: str, value: str, value_type: str) -> None:
        super().__init__()
        self.config_key   = key
        self._value       = value
        self._value_type  = value_type

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Label(f"Edit config: {self.config_key}", classes="modal-title")

            yield Label("Value:", classes="field-label")
            yield Input(value=self._value, id="config-value-input")

            yield Label("Value type:", classes="field-label")
            yield Select(
                options=[
                    ("String",  "string"),
                    ("Number",  "number"),
                    ("Boolean", "boolean"),
                ],
                value=self._value_type,
                id="config-type-select",
            )

            with Horizontal(classes="buttons"):
                yield Button("Save",   variant="primary", id="save-btn")
                yield Button("Cancel", variant="default", id="cancel-btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel-btn":
            self.dismiss(None)
            return

        value      = self.query_one("#config-value-input", Input).value.strip()
        value_type = str(self.query_one("#config-type-select", Select).value)

        if not value:
            self.notify("Value cannot be empty", severity="error")
            return

        self.dismiss({"value": value, "value_type": value_type})


# ── Flags Panel ───────────────────────────────────────────────────────────────

class FlagsPanel(Vertical):

    DEFAULT_CSS = """
    FlagsPanel {
        width: 1fr;
        border: solid $primary;
        padding: 0 1;
    }
    FlagsPanel Label {
        text-style: bold;
        color: $accent;
        padding: 1 0 0 0;
    }
    DataTable { height: 1fr; }
    """

    # Keeping a local copy so toggle/rule-edit can look up flag_id by row
    _flags: list[dict] = []

    def compose(self) -> ComposeResult:
        yield Label("── ACTIVE FLAGS ──")
        yield DataTable(id="flags-table", cursor_type="row", zebra_stripes=True)

    def on_mount(self) -> None:
        table = self.query_one("#flags-table", DataTable)
        table.add_columns("#", "Name", "Status", "Rule")
        self.refresh_flags()

    def refresh_flags(self) -> None:
        table = self.query_one("#flags-table", DataTable)
        # Remember cursor position so it doesn't jump after refresh
        cursor_row = table.cursor_row
        table.clear()
        try:
            self._flags = fetch_flags()
            if not self._flags:
                table.add_row("—", "(no flags yet)", "—", "—")
                return
            for i, flag in enumerate(self._flags, start=1):
                table.add_row(
                    str(i),
                    flag["name"],
                    _status_label(flag["enabled"]),
                    _rule_label(flag["rule_type"], flag["rule_value"]),
                    key=str(flag["id"]),
                )
            # Restore cursor position
            if cursor_row < len(self._flags):
                table.move_cursor(row=cursor_row)
        except Exception as e:
            table.add_row("!", "Error", str(e), "—")

    def get_selected_flag(self) -> Optional[dict]:
        """Return the flag dict for the currently highlighted row."""
        table = self.query_one("#flags-table", DataTable)
        if not self._flags:
            return None
        row = table.cursor_row
        if 0 <= row < len(self._flags):
            return self._flags[row]
        return None

    def apply_delta(self, event: dict) -> None:
        """
        Update a single row in-place when an SSE delta arrives.
        Avoids a full API round-trip for live updates.
        """
        flag_id = event.get("id")
        for i, flag in enumerate(self._flags):
            if flag["id"] == flag_id:
                self._flags[i]["enabled"]    = event.get("enabled", flag["enabled"])
                self._flags[i]["rule_type"]  = event.get("rule_type", flag["rule_type"])
                self._flags[i]["rule_value"] = event.get("rule_value", flag["rule_value"])
                table = self.query_one("#flags-table", DataTable)
                table.update_cell_at(
                    (i, 2), _status_label(self._flags[i]["enabled"])
                )
                table.update_cell_at(
                    (i, 3), _rule_label(
                        self._flags[i]["rule_type"],
                        self._flags[i]["rule_value"],
                    )
                )
                break


# ── Configs Panel ─────────────────────────────────────────────────────────────

class ConfigsPanel(Vertical):

    DEFAULT_CSS = """
    ConfigsPanel {
        width: 1fr;
        border: solid $primary-darken-2;
        padding: 0 1;
    }
    ConfigsPanel Label {
        text-style: bold;
        color: $accent;
        padding: 1 0 0 0;
    }
    """

    _configs: list[dict] = []

    def compose(self) -> ComposeResult:
        yield Label("── CONFIG VARIABLES ──")
        yield ListView(id="configs-list")

    def on_mount(self) -> None:
        self.refresh_configs()

    def refresh_configs(self) -> None:
        lv = self.query_one("#configs-list", ListView)
        lv.clear()
        try:
            self._configs = fetch_configs()
            if not self._configs:
                lv.append(ListItem(Label("  (no configs yet)")))
                return
            for cfg in self._configs:
                lv.append(ListItem(
                    Label(
                        f"  {cfg['key']}  =  \"{cfg['value']}\"  ({cfg['value_type']})"
                    ),
                    name=cfg["key"],
                ))
        except Exception as e:
            lv.append(ListItem(Label(f"  Error: {e}")))

    def get_selected_config(self) -> Optional[dict]:
        lv = self.query_one("#configs-list", ListView)
        if not self._configs:
            return None
        idx = lv.index
        if idx is not None and 0 <= idx < len(self._configs):
            return self._configs[idx]
        return None


# ── Status Bar ────────────────────────────────────────────────────────────────

class StatusBar(Static):

    DEFAULT_CSS = """
    StatusBar { height: 1; padding: 0 1; }
    """

    def set_status(self, ok: bool) -> None:
        if ok:
            self.update("  ✓  Connected · live updates active")
        else:
            self.update("  ✗  Cannot reach server — is uvicorn running?")


# ── SSE Background Worker ─────────────────────────────────────────────────────

class SSEWorker(threading.Thread):
    """
    Background thread that listens to GET /events (SSE).
    Calls app.call_from_thread() to safely post messages to the
    Textual event loop whenever a flag delta arrives.

    Reconnects automatically on network drop with a 3-second back-off.
    """

    def __init__(self, app: "FeatureFlagApp") -> None:
        super().__init__(daemon=True)
        self._app  = app
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:
        import time
        while not self._stop.is_set():
            try:
                with httpx.Client(base_url="http://localhost:8000", timeout=None) as client:
                    with client.stream("GET", "/events") as response:
                        buffer = ""
                        for chunk in response.iter_text():
                            if self._stop.is_set():
                                return
                            buffer += chunk
                            # SSE events are separated by double newlines
                            while "\n\n" in buffer:
                                event_str, buffer = buffer.split("\n\n", 1)
                                self._handle_event(event_str)
            except Exception:
                # Server not reachable — wait then retry
                if not self._stop.is_set():
                    time.sleep(3)

    def _handle_event(self, event_str: str) -> None:
        data_line = ""
        for line in event_str.splitlines():
            if line.startswith("data:"):
                data_line = line[len("data:"):].strip()
        if not data_line:
            return
        try:
            event = json.loads(data_line)
        except json.JSONDecodeError:
            return

        event_type = event.get("type", "")
        if event_type in ("flag_toggled", "rule_updated"):
            self._app.call_from_thread(self._app.on_sse_flag_event, event)


# ── Main App ──────────────────────────────────────────────────────────────────

class FeatureFlagApp(App):

    TITLE = "🚀 Feature Flag & Config Manager"
    SUB_TITLE = "Self-hosted · LaunchDarkly alternative"

    CSS = """
    Screen { background: $surface; }
    Horizontal#body { height: 1fr; }
    """

    BINDINGS = [
        Binding("tab",   "switch_panel", "Switch panel", show=True),
        Binding("r",     "refresh",      "Refresh",      show=True),
        Binding("space", "toggle_flag",  "Toggle flag",  show=True),
        Binding("e",     "edit_rule",    "Edit rule",    show=True),
        Binding("c",     "edit_config",  "Edit config",  show=True),
        Binding("q",     "quit",         "Quit",         show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="body"):
            yield FlagsPanel(id="flags-panel")
            yield ConfigsPanel(id="configs-panel")
        yield StatusBar(id="status-bar")
        yield Footer()

    def on_mount(self) -> None:
        status_bar = self.query_one("#status-bar", StatusBar)
        status_bar.set_status(health_check())
        self.query_one("#flags-table", DataTable).focus()
        # Start SSE background worker
        self._sse_worker = SSEWorker(self)
        self._sse_worker.start()

    def on_unmount(self) -> None:
        self._sse_worker.stop()

    # ── SSE callback (called from worker thread) ──────────────────────────────

    def on_sse_flag_event(self, event: dict) -> None:
        """
        Fired by SSEWorker when a flag_toggled or rule_updated event arrives.
        Updates the DataTable in-place without a full API refresh.
        """
        self.query_one("#flags-panel", FlagsPanel).apply_delta(event)
        flag_name = event.get("name", "unknown")
        event_type = event.get("type", "")
        if event_type == "flag_toggled":
            state = "ON" if event.get("enabled") else "OFF"
            self.notify(
                f"⚡ {flag_name} → {state}  (live update)",
                severity="information",
                timeout=3,
            )
        elif event_type == "rule_updated":
            self.notify(
                f"⚡ {flag_name} rule updated  (live update)",
                severity="information",
                timeout=3,
            )

    # ── Actions ───────────────────────────────────────────────────────────────

    def action_switch_panel(self) -> None:
        flags_table  = self.query_one("#flags-table",  DataTable)
        configs_list = self.query_one("#configs-list", ListView)
        if flags_table.has_focus:
            configs_list.focus()
        else:
            flags_table.focus()

    def action_refresh(self) -> None:
        self.query_one("#flags-panel",   FlagsPanel).refresh_flags()
        self.query_one("#configs-panel", ConfigsPanel).refresh_configs()
        self.query_one("#status-bar",    StatusBar).set_status(health_check())
        self.notify("Refreshed ✓", severity="information", timeout=2)

    def action_toggle_flag(self) -> None:
        """Space — toggle the currently selected flag."""
        flags_table = self.query_one("#flags-table", DataTable)
        if not flags_table.has_focus:
            self.notify("Switch to the Flags panel first (Tab)", timeout=2)
            return

        flag = self.query_one("#flags-panel", FlagsPanel).get_selected_flag()
        if flag is None:
            self.notify("No flag selected", severity="warning", timeout=2)
            return

        try:
            updated = toggle_flag(flag["id"])
            state   = "ON" if updated["enabled"] else "OFF"
            self.query_one("#flags-panel", FlagsPanel).refresh_flags()
            self.notify(f"  {flag['name']} → {state}", severity="information", timeout=2)
        except Exception as e:
            self.notify(f"Toggle failed: {e}", severity="error", timeout=4)

    def action_edit_rule(self) -> None:
        """E — open rule editor modal for the selected flag."""
        flags_table = self.query_one("#flags-table", DataTable)
        if not flags_table.has_focus:
            self.notify("Switch to the Flags panel first (Tab)", timeout=2)
            return

        flag = self.query_one("#flags-panel", FlagsPanel).get_selected_flag()
        if flag is None:
            self.notify("No flag selected", severity="warning", timeout=2)
            return

        def handle_result(result: dict | None) -> None:
            if result is None:
                return
            try:
                update_rule(flag["id"], result["rule_type"], result["rule_value"])
                self.query_one("#flags-panel", FlagsPanel).refresh_flags()
                self.notify(
                    f"Rule updated for {flag['name']}",
                    severity="information",
                    timeout=2,
                )
            except Exception as e:
                self.notify(f"Rule update failed: {e}", severity="error", timeout=4)

        self.push_screen(
            RuleEditorModal(
                flag_id    = flag["id"],
                flag_name  = flag["name"],
                rule_type  = flag["rule_type"],
                rule_value = flag.get("rule_value"),
            ),
            handle_result,
        )

    def action_edit_config(self) -> None:
        """C — open config editor modal for the selected config."""
        configs_list = self.query_one("#configs-list", ListView)
        if not configs_list.has_focus:
            self.notify("Switch to the Configs panel first (Tab)", timeout=2)
            return

        cfg = self.query_one("#configs-panel", ConfigsPanel).get_selected_config()
        if cfg is None:
            self.notify("No config selected", severity="warning", timeout=2)
            return

        def handle_result(result: dict | None) -> None:
            if result is None:
                return
            try:
                update_config(cfg["key"], result["value"], result["value_type"])
                self.query_one("#configs-panel", ConfigsPanel).refresh_configs()
                self.notify(
                    f"Config '{cfg['key']}' updated",
                    severity="information",
                    timeout=2,
                )
            except Exception as e:
                self.notify(f"Config update failed: {e}", severity="error", timeout=4)

        self.push_screen(
            ConfigEditorModal(
                key        = cfg["key"],
                value      = cfg["value"],
                value_type = cfg["value_type"],
            ),
            handle_result,
        )


def main() -> None:
    FeatureFlagApp().run()


if __name__ == "__main__":
    main()