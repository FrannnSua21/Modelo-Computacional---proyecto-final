from __future__ import annotations

import torch
from torch import nn


class SpatiotemporalTransformer(nn.Module):
    """Residual patch Transformer for a 2D geospatial temperature field."""

    def __init__(
        self,
        patch_size: int = 8,
        d_model: int = 96,
        spatial_heads: int = 4,
        temporal_heads: int = 4,
        spatial_layers: int = 2,
        temporal_layers: int = 2,
        dropout: float = 0.1,
        window_size: int = 8,
    ) -> None:
        super().__init__()
        self.patch_size = patch_size
        self.window_size = window_size
        self.input_projection = nn.Linear(patch_size * patch_size * 6, d_model)

        spatial_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=spatial_heads,
            dim_feedforward=d_model * 2,
            dropout=dropout,
            batch_first=True,
        )
        temporal_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=temporal_heads,
            dim_feedforward=d_model * 2,
            dropout=dropout,
            batch_first=True,
        )
        self.spatial_encoder = nn.TransformerEncoder(spatial_layer, spatial_layers)
        self.temporal_encoder = nn.TransformerEncoder(temporal_layer, temporal_layers)
        self.output_projection = nn.Linear(d_model, patch_size * patch_size)

    def forward(
        self,
        history: torch.Tensor,
        numerical: torch.Tensor,
        elevation: torch.Tensor,
        radiation: torch.Tensor,
        humidity: torch.Tensor,
        wind: torch.Tensor,
    ) -> torch.Tensor:
        b, t, h, w = history.shape
        p = self.patch_size
        if h % p or w % p:
            raise ValueError("Field dimensions must be divisible by patch_size")

        x = torch.stack(
            [history, numerical, elevation[:, None].expand(-1, t, -1, -1),
             radiation, humidity, wind],
            dim=-1,
        )
        ph, pw = h // p, w // p
        x = x.reshape(b, t, ph, p, pw, p, 6).permute(0, 1, 2, 4, 3, 5, 6)
        x = x.reshape(b, t, ph * pw, p * p * 6)
        x = self.input_projection(x)

        spatial = self.spatial_encoder(x.reshape(b * t, ph * pw, -1))
        spatial = spatial.reshape(b, t, ph * pw, -1).mean(dim=2)
        temporal = self.temporal_encoder(spatial[:, -self.window_size:])

        residual = self.output_projection(temporal[:, -1])
        residual = residual.reshape(b, ph, pw, p, p).permute(0, 1, 3, 2, 4)
        residual = residual.reshape(b, ph * p, pw * p)
        return numerical[:, -1] + residual

