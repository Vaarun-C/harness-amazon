import os


def grouped(app, cls, method, items, size=8):
    # one Modal call per group, not per item: container start-up and idle time cost more than the work itself
    os.environ.setdefault("MODAL_PROFILE", "flex4bois")
    import modal
    f = getattr(modal.Cls.from_name(app, cls)(), method)
    return [out for group in f.map([items[i:i + size] for i in range(0, len(items), size)]) for out in group]
