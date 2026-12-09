from math import hypot


class ObjectTracker:
    def __init__(
        self,
        max_distance=0.20,
        max_missing=3,
        switch_confirmations=3
    ):
        self.max_distance = max_distance
        self.max_missing = max_missing
        self.switch_confirmations = switch_confirmations

        self.previous_target = None
        self.missing_frames = 0

        self.pending_target = None
        self.pending_count = 0

    def normalize_target(self, target):
        if target is None:
            return None

        normalized = target.copy()

        if normalized["target_type"] in ("face", "person"):
            normalized["target_type"] = "human"
            normalized["label"] = "Manusia"

        return normalized

    def target_group(self, target):
        target_type = target["target_type"]

        if target_type == "human":
            return "human"

        if target_type == "object":
            return target.get("label", "object")

        return target_type

    def distance(self, first, second):
        return hypot(
            first["focus_x"] - second["focus_x"],
            first["focus_y"] - second["focus_y"]
        )

    def update(self, target):
        if target is None:
            self.missing_frames += 1
            self.pending_target = None
            self.pending_count = 0

            if self.missing_frames > self.max_missing:
                self.previous_target = None

            return self.previous_target

        target = self.normalize_target(target)
        self.missing_frames = 0

        if self.previous_target is None:
            self.previous_target = target
            self.pending_target = None
            self.pending_count = 0
            return target

        previous = self.normalize_target(self.previous_target)
        self.previous_target = previous

        same_group = (
            self.target_group(target)
            == self.target_group(previous)
        )

        distance = self.distance(target, previous)

        # Pertahankan dan perbarui target manusia yang sama.
        if same_group and distance <= self.max_distance:
            self.previous_target = target
            self.pending_target = None
            self.pending_count = 0
            return target

        # Toleransi pergeseran posisi pada target manusia.
        if (
            same_group
            and self.target_group(target) == "human"
            and distance <= 0.35
        ):
            self.previous_target = target
            self.pending_target = None
            self.pending_count = 0
            return target

        # Target berbeda perlu dikonfirmasi tiga kali.
        pending_matches = (
            self.pending_target is not None
            and self.target_group(target)
            == self.target_group(self.pending_target)
            and self.distance(target, self.pending_target) <= 0.15
        )

        if pending_matches:
            self.pending_count += 1
        else:
            self.pending_target = target
            self.pending_count = 1

        self.pending_target = target

        if self.pending_count >= self.switch_confirmations:
            self.previous_target = target
            self.pending_target = None
            self.pending_count = 0
            return target

        return self.previous_target
