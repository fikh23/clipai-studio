class FocusSmoother:
    def __init__(self, alpha=0.12, zoom_alpha=0.04):
        self.alpha = max(0.01, min(1.0, alpha))
        self.zoom_alpha = max(0.01, min(1.0, zoom_alpha))
        self.current = None

    def update(self, target):
        if target is None:
            return self.current

        if self.current is None:
            self.current = target.copy()
            return self.current

        result = self.current.copy()

        # Posisi kamera menggunakan smoothing normal.
        for key in ("focus_x", "focus_y"):
            previous = self.current[key]
            desired = target[key]

            result[key] = (
                previous
                + self.alpha * (desired - previous)
            )

        # Zoom bergerak lebih lambat agar tidak mendadak.
        previous_zoom = self.current["zoom"]
        desired_zoom = target["zoom"]

        result["zoom"] = (
            previous_zoom
            + self.zoom_alpha * (desired_zoom - previous_zoom)
        )

        result["target_type"] = target["target_type"]
        result["label"] = target.get("label", "")

        self.current = result
        return result
