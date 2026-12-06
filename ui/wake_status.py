from stt.config import DEFAULT_WAKE_ALIAS, WAKE_ALIASES


class WakeStatus:
    """Track short-lived wake readiness on the home screen."""

    def __init__(self):
        self.continuous_until = None
        self.continuous_alias = DEFAULT_WAKE_ALIAS
        self.single_request = None
        self.single_until = None
        self.single_alias = DEFAULT_WAKE_ALIAS

    def update(self, event, request, data, now):
        if request is None:
            return

        if event == "lumi.wake.ready":
            self.continuous_until = now + 25
            self.continuous_alias = data.get("alias", DEFAULT_WAKE_ALIAS)
        elif event == "lumi.wake.paused" or (
            event == "lumi.wake.mode" and data.get("enabled") is False
        ):
            self.continuous_until = None
        elif event == "lumi.wake.state" and data.get("state") == "listening":
            self.single_request = request
            self.single_until = now + 35
            self.single_alias = data.get("alias", DEFAULT_WAKE_ALIAS)
        elif event == "lumi.wake.detected" and data.get("continuous") is True:
            self.continuous_until = None
        elif request == self.single_request and event in (
            "lumi.wake.detected", "lumi.wake.error", "lumi.wake.state"
        ):
            self.single_request = None
            self.single_until = None

    def remaining(self, now):
        deadline = max(self.continuous_until or 0, self.single_until or 0)
        return max(0, deadline - now)

    def label(self, now):
        if self.single_until is not None and self.single_until > now:
            alias = self.single_alias
        elif self.continuous_until is not None and self.continuous_until > now:
            alias = self.continuous_alias
        else:
            return None
        return WAKE_ALIASES.get(alias if isinstance(alias, str) else None, "Lumi")
