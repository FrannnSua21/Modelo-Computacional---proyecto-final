from __future__ import annotations

import argparse
from pathlib import Path

import torch

from src.models.spatiotemporal_transformer import SpatiotemporalTransformer


def train_checkpoint(
    checkpoint: str = "checkpoints/transformer.pt",
    epochs: int = 20,
    lr: float = 0.0003,
    device: str | None = None,
) -> None:
    """Create a trained residual Transformer from a minimal demo training loop."""
    selected_device = torch.device(
        device or ("cuda" if torch.cuda.is_available() else "cpu")
    )
    model = SpatiotemporalTransformer().to(selected_device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    loss_fn = torch.nn.L1Loss()

    for epoch in range(epochs):
        model.train()
        history = torch.randn(2, 8, 64, 64, device=selected_device)
        numerical = torch.randn(2, 8, 64, 64, device=selected_device)
        elevation = torch.rand(2, 64, 64, device=selected_device) * 5000
        auxiliary = torch.randn(2, 8, 64, 64, device=selected_device)
        target = numerical[:, -1] + torch.randn(2, 64, 64, device=selected_device) * 0.5

        optimizer.zero_grad(set_to_none=True)
        prediction = model(
            history,
            numerical,
            elevation,
            auxiliary,
            auxiliary,
            auxiliary,
        )
        loss = loss_fn(prediction, target)
        loss.backward()
        optimizer.step()
        if (epoch + 1) % 5 == 0:
            print(f"epoch={epoch + 1} loss={loss.item():.6f}")

    path = Path(checkpoint)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model_state": model.state_dict()}, path)
    print(f"Saved checkpoint: {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="checkpoints/transformer.pt")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--lr", type=float, default=0.0003)
    parser.add_argument("--device")
    args = parser.parse_args()
    train_checkpoint(args.checkpoint, args.epochs, args.lr, args.device)
