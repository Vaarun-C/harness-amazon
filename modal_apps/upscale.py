import modal

WEIGHTS = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"

image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("torch==2.9.1", "spandrel", "pillow", "numpy")
         .run_commands(f"python -c \"import urllib.request; urllib.request.urlretrieve('{WEIGHTS}', '/x4.pth')\""))
app = modal.App("harness-upscale", image=image)


# A10: cheapest per photo of all Modal GPUs for this model (1.55 s, $0.00043, 22 Dec 2026 benchmark)
# ~88% of the old bill was containers starting or idling for a photo or two: callers send groups (upscale_many)
@app.cls(gpu="A10", scaledown_window=30, timeout=900)
class Upscaler:
    @modal.enter()
    def load(self):
        from spandrel import ModelLoader
        self.model = ModelLoader().load_from_file("/x4.pth").cuda().eval().half()

    @modal.method()
    def upscale(self, jpg: bytes, longest: int = 1600) -> bytes:
        import io

        import numpy as np
        import torch
        from PIL import Image
        im = Image.open(io.BytesIO(jpg)).convert("RGB")
        x = torch.from_numpy(np.asarray(im)).permute(2, 0, 1)[None].cuda().half() / 255
        with torch.inference_mode():
            y = self.model(x).clamp(0, 1)[0].permute(1, 2, 0).float().cpu().numpy()
        big = Image.fromarray((y * 255).round().astype(np.uint8))
        big.thumbnail((longest, longest), Image.LANCZOS)
        out = io.BytesIO()
        big.save(out, "JPEG", quality=95)
        return out.getvalue()

    @modal.method()
    def upscale_many(self, jpgs: list[bytes], longest: int = 1600) -> list[bytes]:
        return [self.upscale.local(j, longest) for j in jpgs]
