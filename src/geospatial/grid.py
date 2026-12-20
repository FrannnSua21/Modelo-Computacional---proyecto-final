from __future__ import annotations

from dataclasses import dataclass
import numpy as np


PERU_DEPARTMENTS = [
    "Amazonas", "Áncash", "Apurímac", "Arequipa", "Ayacucho", "Cajamarca",
    "Callao", "Cusco", "Huancavelica", "Huánuco", "Ica", "Junín",
    "La Libertad", "Lambayeque", "Lima", "Loreto", "Madre de Dios",
    "Moquegua", "Pasco", "Piura", "Puno", "San Martín", "Tacna", "Tumbes",
    "Ucayali",
]


@dataclass(frozen=True)
class PeruGrid:
    """Regular national grid in a simplified projected coordinate system."""

    width: int = 64
    height: int = 64
    west: float = -81.35
    east: float = -68.65
    south: float = -18.35
    north: float = -0.03

    @property
    def longitude(self) -> np.ndarray:
        return np.linspace(self.west, self.east, self.width)

    @property
    def latitude(self) -> np.ndarray:
        return np.linspace(self.south, self.north, self.height)

    def coordinates(self) -> tuple[np.ndarray, np.ndarray]:
        lon, lat = np.meshgrid(self.longitude, self.latitude)
        return lon, lat

