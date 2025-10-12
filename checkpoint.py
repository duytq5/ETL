"""Checkpoint utility for managing ETL progress.

Allows pausing and resuming data loading for huge datasets.
"""

import os
from pathlib import Path
from typing import Optional
from loguru import logger


class CheckpointManager:
    """Manages checkpoints for ETL processes."""

    def __init__(self, checkpoint_dir: str = "checkpoints"):
        """Initialize checkpoint manager.

        Args:
            checkpoint_dir: Directory to store checkpoint files
        """
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(exist_ok=True)

    def _get_checkpoint_path(self, name: str) -> Path:
        """Get path to checkpoint file."""
        return self.checkpoint_dir / f"{name}.txt"

    def save_checkpoint(self, name: str, value) -> None:
        """Save checkpoint with current value (can be int or string).

        Args:
            name: Name of the checkpoint (e.g., 'concepts', 'courses')
            value: Value to save (line number or custom format like 'field:line')
        """
        checkpoint_path = self._get_checkpoint_path(name)
        with open(checkpoint_path, 'w') as f:
            f.write(str(value))
        logger.info(f"Checkpoint saved: {name} = {value}")

    def load_checkpoint(self, name: str):
        """Load checkpoint and return the saved value.

        Args:
            name: Name of the checkpoint

        Returns:
            Saved value (as string), or None if no checkpoint exists.
            The caller should parse the value as needed (int, or custom format).
        """
        checkpoint_path = self._get_checkpoint_path(name)
        if not checkpoint_path.exists():
            logger.info(f"No checkpoint found for {name}, starting from beginning")
            return None

        with open(checkpoint_path, 'r') as f:
            value = f.read().strip()

        logger.info(f"Checkpoint loaded: {name} = {value}")
        return value

    def clear_checkpoint(self, name: str) -> None:
        """Clear/delete a checkpoint file.

        Args:
            name: Name of the checkpoint to clear
        """
        checkpoint_path = self._get_checkpoint_path(name)
        if checkpoint_path.exists():
            checkpoint_path.unlink()
            logger.info(f"Checkpoint cleared: {name}")
        else:
            logger.warning(f"No checkpoint to clear: {name}")

    def list_checkpoints(self) -> list[str]:
        """List all available checkpoints.

        Returns:
            List of checkpoint names
        """
        checkpoints = []
        for file in self.checkpoint_dir.glob("*.txt"):
            checkpoints.append(file.stem)
        return checkpoints

    def get_checkpoint_info(self, name: str) -> dict:
        """Get information about a checkpoint.

        Args:
            name: Name of the checkpoint

        Returns:
            Dictionary with checkpoint information
        """
        checkpoint_path = self._get_checkpoint_path(name)
        if not checkpoint_path.exists():
            return {"exists": False, "name": name}

        value = self.load_checkpoint(name)
        return {
            "exists": True,
            "name": name,
            "value": value,
            "path": str(checkpoint_path)
        }