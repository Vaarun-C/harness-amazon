import modal

image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("rapidocr==3.10.1", "onnxruntime==1.32.0", "opencv-python-headless", "pillow")
         .run_commands("python -c \"from rapidocr import RapidOCR; RapidOCR()\""))  # bake the models into the image
app = modal.App("harness-ocr", image=image)


@app.cls(cpu=2, scaledown_window=30, timeout=600)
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

    @modal.method()
    def read_many(self, jpgs: list[bytes]) -> list:
        return [self.read.local(j) for j in jpgs]


masks = modal.Image.debian_slim(python_version="3.12").pip_install(
    "rembg==2.0.94", "onnxruntime==1.32.0", "pillow", "numpy").run_commands(
    "python -c \"from rembg import new_session; new_session('isnet-general-use')\"")


@app.cls(image=masks, cpu=4, memory=4096, scaledown_window=30, timeout=600)
class Masker:
    @modal.enter()
    def load(self):
        from rembg import new_session
        self.session = new_session("isnet-general-use")

    @modal.method()
    def mask(self, jpg: bytes) -> tuple:
        import io
        import numpy as np
        from PIL import Image
        from rembg import remove
        im = Image.open(io.BytesIO(jpg)).convert("RGB")
        m = np.array(remove(im, session=self.session, post_process_mask=True))[:, :, 3] > 20
        return m.shape, np.packbits(m).tobytes()

    @modal.method()
    def mask_many(self, jpgs: list[bytes]) -> list:
        return [self.mask.local(j) for j in jpgs]
