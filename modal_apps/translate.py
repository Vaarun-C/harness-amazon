import modal

MODEL = "tencent/HY-MT1.5-1.8B"
PROMPT = "Translate the following segment into English, without additional explanation.\n\n{}"

image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("torch==2.9.1", "transformers==4.56.0", "accelerate", "huggingface_hub")
         .run_commands(f"python -c \"from huggingface_hub import snapshot_download; snapshot_download('{MODEL}', local_dir='/model')\""))
app = modal.App("harness-translate", image=image)


@app.cls(gpu="L4", scaledown_window=120, timeout=900)
class Translator:
    @modal.enter()
    def load(self):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained("/model", padding_side="left")
        self.model = AutoModelForCausalLM.from_pretrained("/model", dtype=torch.bfloat16).to("cuda")

    @modal.method()
    def translate(self, texts: list[str]) -> list[str]:
        out = []
        for i in range(0, len(texts), 32):
            msgs = [[{"role": "user", "content": PROMPT.format(t)}] for t in texts[i:i + 32]]
            enc = self.tok.apply_chat_template(msgs, add_generation_prompt=True, return_tensors="pt", padding=True,
                                               return_dict=True).to("cuda")
            gen = self.model.generate(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"], max_new_tokens=128, do_sample=False, repetition_penalty=1.05)
            out += [self.tok.decode(g[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip() for g in gen]
        return out
