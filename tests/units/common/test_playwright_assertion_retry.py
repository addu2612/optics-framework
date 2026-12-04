"""Polling schedule for simple browser CSS assertions, with a deterministic clock."""

import pytest

from tests.units.fakes import Phone, PhoneDriver, PhoneSource, phone_screen


@pytest.mark.parametrize(("first_delay", "appears_at", "observed"), [
    pytest.param(0, 0.06, [0, 0.10], id="delayed-dom-uses-early-retry"),
    pytest.param(0, 0.35, [0, 0.10, 0.50], id="regular-slot-does-not-move"),
    pytest.param(0.15, 0.35, [0, 0.50], id="skip-expired-early-slot"),
    pytest.param(0.8, 0.85, [0, 0.80, 1.30], id="slow-first-miss-does-not-add-a-probe"),
])
def test_single_css_playwright_assertion_retries(fake_time, first_delay, appears_at, observed):
    class TimedBrowserSource(PhoneSource):
        REQUIRED_DRIVER_TYPE = "playwright"

        def check_elements(self, elements, visible=False):
            calls.append(fake_time.now)
            present = fake_time.now - started >= appears_at
            if len(calls) == 1:
                fake_time.sleep(first_delay)
            return [present for _ in elements]

    calls = []
    started = fake_time.now
    phone = Phone([])
    screen = phone_screen(phone, sources=[TimedBrowserSource(phone, PhoneDriver(phone))])
    assert screen.assert_presence(["css=#saved"], "CSS", timeout=2)[0] is True
    elapsed = [call - calls[0] for call in calls]
    assert elapsed == pytest.approx(observed, abs=0.02)
