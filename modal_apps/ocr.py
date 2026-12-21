import modal

image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("rapidocr==3.10.1", "onnxruntime==1.32.0", "opencv-python-headless", "pillow")
         .run_commands("python -c \"from rapidocr import RapidOCR; RapidOCR()\""))  # bake the models into the image
app = modal.App("harness-ocr", image=image)


@app.cls(cpu=2, scaledown_window=120, timeout=600)
class Reader:
    @modal.enter()
    def load(self):
        from rapidocr import RapidOCR
        self.ocr = RapidOCR(params={"Global.log_level": "error"})

    @modal.method()
    def read(self, jpg: bytes) -> list:
        out = self.ocr(jpg)
        boxes = out.boxes.tolist() if out.boxes is not None else []
        return [[t, float(s), b] for t, s, b in zip(out.txts or (), out.scores or (), boxes)]
