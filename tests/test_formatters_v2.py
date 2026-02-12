"""Tests for new v2 formatters — bar_chart, sparkline, pct_color."""

from __future__ import annotations

import pytest

from chamber_cli.formatters import bar_chart, sparkline, pct_color


class TestBarChart:
    def test_full_bar(self):
        result = bar_chart(100, 100, width=10)
        assert "█" in result
        assert "░" not in result
        assert len(result) == 10

    def test_empty_bar(self):
        result = bar_chart(0, 100, width=10)
        assert "░" in result
        assert len(result) == 10

    def test_half_bar(self):
        result = bar_chart(50, 100, width=10)
        assert "█" in result
        assert "░" in result
        assert len(result) == 10

    def test_zero_max(self):
        result = bar_chart(50, 0, width=10)
        assert result == "░" * 10

    def test_over_max(self):
        result = bar_chart(200, 100, width=10)
        assert result == "█" * 10

    def test_negative_value(self):
        result = bar_chart(-10, 100, width=10)
        assert len(result) == 10


class TestSparkline:
    def test_basic(self):
        result = sparkline([1, 2, 3, 4, 5])
        assert len(result) == 5
        assert result[0] == "▁"
        assert result[-1] == "█"

    def test_empty(self):
        assert sparkline([]) == ""

    def test_constant(self):
        result = sparkline([5, 5, 5])
        assert len(result) == 3

    def test_single_value(self):
        result = sparkline([42])
        assert len(result) == 1


class TestPctColor:
    def test_high_red(self):
        assert pct_color(95) == "red"
        assert pct_color(90) == "red"

    def test_medium_yellow(self):
        assert pct_color(85) == "yellow"
        assert pct_color(70) == "yellow"

    def test_low_green(self):
        assert pct_color(50) == "green"
        assert pct_color(0) == "green"
