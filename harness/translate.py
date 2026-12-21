import os
from pathlib import Path

LOCAL_MODEL = Path("data/models/quickmt-zh-en")


def remote(texts):
    os.environ.setdefault("MODAL_PROFILE", "flex4bois")
    import modal
    t = modal.Cls.from_name("harness-translate", "Translator")()
    return [x for part in t.translate.map([texts[i:i + 200] for i in range(0, len(texts), 200)]) for x in part]


def local(texts):
    import ctranslate2
    import sentencepiece as spm
    from huggingface_hub import snapshot_download
    m = Path(snapshot_download("quickmt/quickmt-zh-en", local_dir=LOCAL_MODEL))
    src, tgt = spm.SentencePieceProcessor(str(m / "src.spm.model")), spm.SentencePieceProcessor(str(m / "tgt.spm.model"))
    out = ctranslate2.Translator(str(m), device="cpu", compute_type="int8").translate_batch(
        [src.encode(x, out_type=str) for x in texts], max_batch_size=32, beam_size=4)
    return [tgt.decode(o.hypotheses[0]) for o in out]


_done = {}


def english(texts):
    new = [t for t in dict.fromkeys(texts) if t not in _done]
    if new:
        try:
            out = remote(new)
        except Exception as e:
            print("Modal translator failed, using local quickmt:", e)
            out = local(new)
        _done.update(zip(new, out))
    return {t: _done[t] for t in texts}
