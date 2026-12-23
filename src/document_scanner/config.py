"""Central configuration shared by scanner pipeline stages."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ScannerConfig:
    """Default scanner parameters.

    Values are validated here so GUI, CLI, and batch evaluation use the same
    rules. Algorithm stages will consume this object in later phases.
    """

    blur_kernel: int = 5
    canny_low: int = 50
    canny_high: int = 150
    min_contour_area_ratio: float = 0.10
    polygon_epsilon_ratio: float = 0.03
    adaptive_block_size: int = 21
    adaptive_c: float = 10.0

    def validate(self) -> None:
        """Raise ``ValueError`` when a parameter violates its contract."""

        if (
            not isinstance(self.blur_kernel, int)
            or isinstance(self.blur_kernel, bool)
            or self.blur_kernel <= 0
            or self.blur_kernel % 2 == 0
        ):
            raise ValueError("blur_kernel must be a positive odd integer")
        if any(
            not isinstance(value, int) or isinstance(value, bool)
            for value in (self.canny_low, self.canny_high)
        ) or not 0 <= self.canny_low < self.canny_high <= 255:
            raise ValueError("Canny thresholds must satisfy 0 <= low < high <= 255")
        if not 0.0 < self.min_contour_area_ratio <= 1.0:
            raise ValueError("min_contour_area_ratio must be in (0, 1]")
        if not 0.0 < self.polygon_epsilon_ratio < 1.0:
            raise ValueError("polygon_epsilon_ratio must be in (0, 1)")
        if (
            not isinstance(self.adaptive_block_size, int)
            or isinstance(self.adaptive_block_size, bool)
            or self.adaptive_block_size < 3
            or self.adaptive_block_size % 2 == 0
        ):
            raise ValueError("adaptive_block_size must be an odd integer >= 3")

