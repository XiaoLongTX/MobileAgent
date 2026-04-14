"""Unified mobile app and web automation testing platform."""

from .types import AssertionSpec, StepSpec, TestCase
from .tool_adapter import ToolAdapter

__all__ = ["AssertionSpec", "StepSpec", "TestCase", "ToolAdapter"]
