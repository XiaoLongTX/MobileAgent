from __future__ import annotations

import re
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .base import PlatformAdapter


BOUNDS_RE = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")


class AndroidAdapter(PlatformAdapter):
    def __init__(self, config: dict[str, Any], run_dir: Path) -> None:
        super().__init__(config, run_dir)
        self.adb_path = self.config.get("adb_path", "adb")
        self.device = self.config.get("device")
        self.ui_dir = run_dir / "ui"
        self.ui_dir.mkdir(parents=True, exist_ok=True)

    def _device_args(self) -> list[str]:
        if self.device:
            return ["-s", self.device]
        return []

    def _adb(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        command = [self.adb_path, *self._device_args(), *args]
        result = subprocess.run(command, capture_output=True, text=True)
        if check and result.returncode != 0:
            raise RuntimeError(f"ADB command failed: {' '.join(command)}\n{result.stderr.strip()}")
        return result

    def setup(self) -> None:
        self._adb("get-state")

    def snapshot(self, name: str) -> str:
        path = self.screenshot_dir / f"{name}.png"
        with path.open("wb") as handle:
            result = subprocess.run(
                [self.adb_path, *self._device_args(), "exec-out", "screencap", "-p"],
                capture_output=True,
            )
            if result.returncode != 0:
                raise RuntimeError(result.stderr.decode("utf-8", errors="ignore"))
            handle.write(result.stdout)
        self.last_screenshot_path = str(path)
        return str(path)

    def _dump_ui(self) -> tuple[str, list[dict[str, Any]]]:
        self._adb("shell", "uiautomator", "dump", "/sdcard/window_dump.xml")
        xml_result = self._adb("exec-out", "cat", "/sdcard/window_dump.xml")
        xml_path = self.ui_dir / f"window_dump_{int(time.time() * 1000)}.xml"
        xml_path.write_text(xml_result.stdout, encoding="utf-8")
        nodes = self._parse_nodes(xml_result.stdout)
        return str(xml_path), nodes

    def _parse_nodes(self, xml_content: str) -> list[dict[str, Any]]:
        root = ET.fromstring(xml_content)
        nodes: list[dict[str, Any]] = []
        for element in root.iter("node"):
            bounds = element.attrib.get("bounds", "")
            match = BOUNDS_RE.fullmatch(bounds)
            if not match:
                continue
            x1, y1, x2, y2 = (int(value) for value in match.groups())
            text = element.attrib.get("text", "")
            desc = element.attrib.get("content-desc", "")
            resource_id = element.attrib.get("resource-id", "")
            clickable = element.attrib.get("clickable", "false") == "true"
            center_x = (x1 + x2) // 2
            center_y = (y1 + y2) // 2
            nodes.append(
                {
                    "text": text,
                    "description": desc,
                    "resource_id": resource_id,
                    "clickable": clickable,
                    "bounds": [x1, y1, x2, y2],
                    "center": [center_x, center_y],
                    "class_name": element.attrib.get("class", ""),
                }
            )
        return nodes

    def _find_nodes(self, nodes: list[dict[str, Any]], key: str, value: str) -> list[dict[str, Any]]:
        value_lower = value.strip().lower()
        matches = []
        for node in nodes:
            field = str(node.get(key, "")).strip().lower()
            if field and (field == value_lower or value_lower in field):
                matches.append(node)
        return matches

    def _smallest(self, nodes: list[dict[str, Any]]) -> dict[str, Any]:
        return min(nodes, key=lambda item: (item["bounds"][2] - item["bounds"][0]) * (item["bounds"][3] - item["bounds"][1]))

    def _match_coordinate_to_node(self, x: int, y: int, nodes: list[dict[str, Any]]) -> dict[str, Any] | None:
        hits = []
        for node in nodes:
            x1, y1, x2, y2 = node["bounds"]
            if x1 <= x <= x2 and y1 <= y <= y2:
                hits.append(node)
        if not hits:
            return None
        return self._smallest(hits)

    def _current_focus(self) -> dict[str, str]:
        output = self._adb("shell", "dumpsys", "window", "windows").stdout
        patterns = [r"mCurrentFocus.+? ([^ ]+)/([^ }]+)", r"mFocusedApp.+? ([^ ]+)/([^ }]+)"]
        for pattern in patterns:
            match = re.search(pattern, output)
            if match:
                return {"package": match.group(1), "activity": match.group(2)}
        return {"package": "", "activity": ""}

    def _send_text(self, text: str) -> None:
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        self._adb("shell", "ime", "enable", "com.android.adbkeyboard/.AdbIME")
        self._adb("shell", "ime", "set", "com.android.adbkeyboard/.AdbIME")
        time.sleep(0.1)
        self._adb("shell", "am", "broadcast", "-a", "ADB_INPUT_TEXT", "--es", "msg", escaped)
        time.sleep(0.1)
        self._adb("shell", "ime", "disable", "com.android.adbkeyboard/.AdbIME", check=False)

    def execute(self, action: str, params: dict[str, Any]) -> dict[str, Any]:
        xml_path, nodes = self._dump_ui()
        record: dict[str, Any] = {"action": action, "params": dict(params), "ui_xml_path": xml_path}

        if action == "open_app":
            package = params["package"]
            self._adb("shell", "monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1")
            record["resolved"] = {"package": package}
        elif action == "tap":
            x, y = int(params["x"]), int(params["y"])
            self._adb("shell", "input", "tap", str(x), str(y))
            node = self._match_coordinate_to_node(x, y, nodes)
            if node:
                record["matched_node"] = node
        elif action == "tap_text":
            node = self._smallest(self._find_nodes(nodes, "text", params["text"]))
            x, y = node["center"]
            self._adb("shell", "input", "tap", str(x), str(y))
            record["matched_node"] = node
        elif action == "tap_description":
            node = self._smallest(self._find_nodes(nodes, "description", params["description"]))
            x, y = node["center"]
            self._adb("shell", "input", "tap", str(x), str(y))
            record["matched_node"] = node
        elif action == "tap_resource_id":
            node = self._smallest(self._find_nodes(nodes, "resource_id", params["resource_id"]))
            x, y = node["center"]
            self._adb("shell", "input", "tap", str(x), str(y))
            record["matched_node"] = node
        elif action == "long_press":
            x, y = int(params["x"]), int(params["y"])
            duration = int(params.get("duration_ms", 800))
            self._adb("shell", "input", "swipe", str(x), str(y), str(x), str(y), str(duration))
        elif action == "swipe":
            self._adb(
                "shell",
                "input",
                "swipe",
                str(int(params["x1"])),
                str(int(params["y1"])),
                str(int(params["x2"])),
                str(int(params["y2"])),
                str(int(params.get("duration_ms", 800))),
            )
        elif action == "type_text":
            self._send_text(params["text"])
        elif action == "system_button":
            button = str(params["button"]).lower()
            key_map = {"back": "4", "home": "3", "enter": "66", "menu": "82"}
            if button not in key_map:
                raise ValueError(f"Unsupported system button: {button}")
            self._adb("shell", "input", "keyevent", key_map[button])
        elif action == "key":
            self._adb("shell", "input", "keyevent", str(params["key"]))
        elif action == "wait":
            time.sleep(float(params.get("seconds", 2)))
        else:
            raise ValueError(f"Unsupported Android action: {action}")

        record["focus_after"] = self._current_focus()
        return record

    def observe(self) -> dict[str, Any]:
        xml_path, nodes = self._dump_ui()
        focus = self._current_focus()
        visible_text = []
        for node in nodes:
            if node["text"]:
                visible_text.append(node["text"])
            elif node["description"]:
                visible_text.append(node["description"])
        return {
            "platform": "android",
            "package": focus["package"],
            "activity": focus["activity"],
            "ui_xml_path": xml_path,
            "nodes": nodes,
            "visible_text": visible_text,
            "visible_text_joined": "\n".join(visible_text[:80]),
            "screenshot_path": self.last_screenshot_path,
        }

    def teardown(self) -> None:
        return
