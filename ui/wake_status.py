class WakeStatus:
    """Track short-lived wake readiness on the home screen."""

    def __init__(self):
        self.continuous_until = None
        self.single_request = None
        self.single_until = None

    def update(self, event, request, data, now):
        if request is None:
            return

        if event == "lumi.wake.ready":
            self.continuous_until = now + 25
        elif event == "lumi.wake.paused" or (
            event == "lumi.wake.mode" and data.get("enabled") is False
        ):
            self.continuous_until = None
        elif event == "lumi.wake.state" and data.get("state") == "listening":
            self.single_request = request
            self.single_until = now + 35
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
