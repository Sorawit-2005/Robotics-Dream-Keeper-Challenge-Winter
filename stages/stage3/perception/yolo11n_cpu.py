"""Run a standard YOLO11n detection export through ONNX Runtime on the CPU."""

from time import perf_counter

import cv2
import numpy as np


class OnnxDetector:
    def __init__(self, model_path, class_count):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        self.session = ort.InferenceSession(
            str(model_path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.input = self.session.get_inputs()[0]
        outputs = self.session.get_outputs()
        if self.input.shape != [1, 3, 640, 640] or len(outputs) != 1:
            raise ValueError("Expected the standard 640 x 640 YOLO11n CPU export")
        if outputs[0].shape != [1, 4 + class_count, 8400]:
            raise ValueError(f"ONNX output does not match the {class_count}-class manifest")

    def infer(self, frame):
        start = perf_counter()
        height, width = frame.shape[:2]
        scale = 640 / max(height, width)
        resized_w, resized_h = round(width * scale), round(height * scale)
        left, top = (640 - resized_w) // 2, (640 - resized_h) // 2
        padded = np.full((640, 640, 3), 114, dtype=np.uint8)
        padded[top:top + resized_h, left:left + resized_w] = cv2.resize(
            frame, (resized_w, resized_h)
        )
        tensor = cv2.dnn.blobFromImage(padded, 1 / 255, swapRB=True)
        pre_done = perf_counter()
        (output,) = self.session.run(None, {self.input.name: tensor})
        infer_done = perf_counter()

        predictions = output[0].T
        class_ids = predictions[:, 4:].argmax(axis=1)
        scores = predictions[:, 4:].max(axis=1)
        candidates = scores > 0.25
        scores, class_ids = scores[candidates], class_ids[candidates]
        boxes = predictions[candidates, :4].copy()
        boxes[:, :2] -= boxes[:, 2:] / 2

        detections = []
        for cls in np.unique(class_ids):
            members = np.flatnonzero(class_ids == cls)
            keep = cv2.dnn.NMSBoxes(boxes[members], scores[members], 0.25, 0.7)
            for index in np.asarray(keep, dtype=int).reshape(-1):
                row = members[index]
                x, y, w, h = boxes[row]
                x0, x1 = np.clip((np.array([x, x + w]) - left) / scale, 0, width)
                y0, y1 = np.clip((np.array([y, y + h]) - top) / scale, 0, height)
                if x1 > x0 and y1 > y0:
                    detections.append((int(cls), float(scores[row]), x0, y0, x1, y1))
        return detections, (pre_done - start, infer_done - pre_done, perf_counter() - infer_done)
