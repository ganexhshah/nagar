"""Export a trained NAGAR-X PyTorch Faster R-CNN checkpoint to ONNX and verify with ONNX Runtime."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nagar_ai.config import CLASS_ID_TO_NAME
from nagar_ai.model import build_detection_model


class OnnxExportWrapper(torch.nn.Module):
    """Wraps TorchVision Faster R-CNN to return flat (boxes, labels, scores) tensors."""

    def __init__(self, model: torch.nn.Module) -> None:
        super().__init__()
        self.model = model

    def forward(self, image: torch.Tensor):
        # Expects single CHW float32 tensor in [0, 1]
        out = self.model([image])[0]
        return out["boxes"], out["labels"], out["scores"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Export NAGAR-X PyTorch weights to ONNX")
    parser.add_argument("--weights", type=str, required=True, help="Path to .pt checkpoint")
    parser.add_argument(
        "--arch",
        type=str,
        default="mobilenet_v3_fpn",
        choices=["mobilenet_v3_fpn", "resnet50_fpn_v2"],
    )
    parser.add_argument("--out-onnx", type=str, required=True, help="Output .onnx path")
    parser.add_argument("--height", type=int, default=640)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--opset", type=int, default=17)
    args = parser.parse_args()

    ckpt_path = Path(args.weights)
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt_path}")

    model = build_detection_model(
        arch=args.arch,
        num_classes=len(CLASS_ID_TO_NAME),
        pretrained_backbone=False,
    )
    checkpoint = torch.load(ckpt_path, map_location="cpu", weights_only=True)
    state_dict = (
        checkpoint["model_state_dict"]
        if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint
        else checkpoint
    )
    model.load_state_dict(state_dict)
    model.eval()

    wrapper = OnnxExportWrapper(model).eval()
    dummy = torch.rand(3, args.height, args.width, dtype=torch.float32)

    out_path = Path(args.out_onnx)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    torch.onnx.export(
        wrapper,
        (dummy,),
        str(out_path),
        opset_version=args.opset,
        dynamo=False,
        input_names=["image_chw"],
        output_names=["boxes", "labels", "scores"],
        dynamic_axes={
            "image_chw": {1: "height", 2: "width"},
            "boxes": {0: "num_detections"},
            "labels": {0: "num_detections"},
            "scores": {0: "num_detections"},
        },
    )
    print(f"Exported ONNX model: {out_path} ({out_path.stat().st_size / (1024 * 1024):.2f} MB)")

    try:
        import onnxruntime as ort

        sess = ort.InferenceSession(str(out_path), providers=["CPUExecutionProvider"])
        ort_outs = sess.run(None, {"image_chw": dummy.numpy().astype(np.float32)})
        print(
            "ONNX Runtime verification PASSED | "
            f"boxes={ort_outs[0].shape}, labels={ort_outs[1].shape}, scores={ort_outs[2].shape}"
        )
    except ImportError:
        print("Note: onnxruntime not installed locally; skipped runtime verification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
