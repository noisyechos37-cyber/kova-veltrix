"""
Kova Veltrix — KovaLoRA
Manages fine-tuning data collection, training preparation, and Ollama Modelfile export.

NOTE: Actual gradient-level LoRA training requires a supported training framework
(e.g. llama.cpp finetune, Axolotl, Unsloth). This module handles the data pipeline
and orchestration; plug in your preferred trainer in `train()`.
"""

import json
import logging
import os
import subprocess
from datetime import datetime
from pathlib import Path

log = logging.getLogger(__name__)

DEFAULT_DATA_DIR = Path.home() / ".kova_veltrix" / "lora"
FEEDBACK_FILE = DEFAULT_DATA_DIR / "feedback.jsonl"
TRAINING_FILE = DEFAULT_DATA_DIR / "training_data.jsonl"
MODELFILE_PATH = DEFAULT_DATA_DIR / "Modelfile"


class KovaLoRA:
    """Handles feedback collection, training data preparation, and Ollama export."""

    def __init__(self, data_dir: Path = None):
        self.data_dir = Path(data_dir) if data_dir else DEFAULT_DATA_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.feedback_path = self.data_dir / "feedback.jsonl"
        self.training_path = self.data_dir / "training_data.jsonl"
        self.modelfile_path = self.data_dir / "Modelfile"

    # ── Feedback collection ───────────────────────────────────────────────────

    def collect_feedback(
        self,
        prompt: str,
        response: str,
        rating: int,
        comment: str = "",
    ) -> None:
        """
        Append a rated prompt-response pair to the feedback log.

        rating: 1 (poor) – 5 (excellent)
        """
        entry = {
            "ts": datetime.utcnow().isoformat(),
            "prompt": prompt,
            "response": response,
            "rating": max(1, min(5, rating)),
            "comment": comment,
        }
        with open(self.feedback_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        log.info("Feedback recorded (rating=%d).", rating)

    def load_feedback(self) -> list:
        if not self.feedback_path.exists():
            return []
        entries = []
        with open(self.feedback_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
        return entries

    # ── Training data preparation ─────────────────────────────────────────────

    def prepare_training_data(self, min_rating: int = 4) -> int:
        """
        Convert high-rated feedback into Alpaca-style training examples.
        Returns the number of examples written.
        """
        feedback = self.load_feedback()
        good = [e for e in feedback if e.get("rating", 0) >= min_rating]
        if not good:
            log.warning("No feedback meets the minimum rating of %d.", min_rating)
            return 0

        with open(self.training_path, "w", encoding="utf-8") as f:
            for entry in good:
                record = {
                    "instruction": entry["prompt"],
                    "input": "",
                    "output": entry["response"],
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        log.info("Wrote %d training examples to %s.", len(good), self.training_path)
        return len(good)

    # ── Training ──────────────────────────────────────────────────────────────

    def train(
        self,
        base_model: str = "llama3",
        output_dir: str = None,
        epochs: int = 3,
        trainer: str = "axolotl",
    ) -> bool:
        """
        Launch a fine-tuning run using the prepared training data.

        trainer options:
          "axolotl"   — calls `accelerate launch -m axolotl.cli.train config.yml`
          "llamacpp"  — calls `llama.cpp/finetune` CLI
          "custom"    — override by subclassing and replacing this method

        Returns True if the subprocess exited with code 0.
        """
        n = self.prepare_training_data()
        if n == 0:
            log.error("No training data available. Aborting.")
            return False

        output_dir = output_dir or str(self.data_dir / "checkpoints")
        os.makedirs(output_dir, exist_ok=True)

        if trainer == "axolotl":
            config = self._write_axolotl_config(base_model, output_dir, epochs)
            cmd = ["accelerate", "launch", "-m", "axolotl.cli.train", str(config)]
        elif trainer == "llamacpp":
            cmd = [
                "llama.cpp/finetune",
                "--model-base", base_model,
                "--train-data", str(self.training_path),
                "--output", output_dir,
                "--epochs", str(epochs),
            ]
        else:
            log.error("Unknown trainer '%s'.", trainer)
            return False

        log.info("Starting training: %s", " ".join(cmd))
        result = subprocess.run(cmd, check=False)
        success = result.returncode == 0
        if success:
            log.info("Training completed. Checkpoints at %s", output_dir)
        else:
            log.error("Training failed with exit code %d.", result.returncode)
        return success

    def _write_axolotl_config(self, base_model: str, output_dir: str, epochs: int) -> Path:
        config = {
            "base_model": base_model,
            "data_files": [str(self.training_path)],
            "output_dir": output_dir,
            "num_epochs": epochs,
            "sequence_len": 2048,
            "micro_batch_size": 2,
            "gradient_accumulation_steps": 4,
            "lora_r": 16,
            "lora_alpha": 32,
            "lora_dropout": 0.05,
            "lora_target_modules": ["q_proj", "v_proj"],
            "dataset_type": "alpaca",
            "bf16": True,
        }
        config_path = self.data_dir / "axolotl_config.yml"
        try:
            import yaml
            with open(config_path, "w") as f:
                yaml.dump(config, f)
        except ImportError:
            with open(config_path, "w") as f:
                for k, v in config.items():
                    f.write(f"{k}: {json.dumps(v)}\n")
        return config_path

    # ── Load adapter ─────────────────────────────────────────────────────────

    def load(self, checkpoint_path: str) -> bool:
        """
        Verify that a trained adapter checkpoint exists.
        Actual loading depends on the inference backend.
        """
        path = Path(checkpoint_path)
        if path.exists():
            log.info("Adapter found at %s. Load it via your inference backend.", path)
            return True
        log.error("Checkpoint not found: %s", checkpoint_path)
        return False

    # ── Ollama export ─────────────────────────────────────────────────────────

    def export_for_ollama(
        self,
        adapter_path: str,
        base_model: str = "llama3",
        new_model_name: str = "kova-veltrix",
    ) -> bool:
        """
        Write an Ollama Modelfile and register the fine-tuned model.
        Requires `ollama` CLI to be installed and running.
        """
        modelfile_content = (
            f"FROM {base_model}\n"
            f"ADAPTER {adapter_path}\n"
            f'\nSYSTEM """\n'
            f"You are Kova, an expert AI game-development partner.\n"
            f'"""\n'
        )
        with open(self.modelfile_path, "w", encoding="utf-8") as f:
            f.write(modelfile_content)
        log.info("Modelfile written to %s", self.modelfile_path)

        result = subprocess.run(
            ["ollama", "create", new_model_name, "-f", str(self.modelfile_path)],
            check=False,
        )
        if result.returncode == 0:
            log.info("Ollama model '%s' created successfully.", new_model_name)
            return True
        log.error("ollama create failed with exit code %d.", result.returncode)
        return False
