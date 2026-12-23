from concurrent.futures import ThreadPoolExecutor

import httpx

from harness.config import env
from harness.wire import pack, unpack


class OverLimit(Exception):
    pass  # monthly limit reached: stop, don't fall back to the local models


def _client():
    # Modal can take minutes when a container starts cold
    return httpx.Client(transport=httpx.HTTPTransport(retries=3), timeout=900)


def ask(action, **args):
    with _client() as client:
        r = client.post(env("MODAL_URL"), headers={"x-modal-key": env("MODAL_KEY")}, json={"action": action, **args})
    if r.status_code == 402:
        raise OverLimit(r.json()["error"] + ": ask Varun")
    if r.is_error:
        raise RuntimeError(f"Modal endpoint answered {r.status_code}: {r.text[:300]}")
    return r.json()


def _job(app, cls, method, items):
    new = ask("new_job")
    with _client() as client:
        client.put(new["put"], content=pack(items)).raise_for_status()
        done = ask("run_job", job=new["job"], app=app, cls=cls, method=method)
        return unpack(client.get(done["get"]).raise_for_status().content)


def grouped(app, cls, method, items, size=8):
    # one Modal call per group, not per item: container start-up and idle time cost more than the work itself
    groups = [items[i:i + size] for i in range(0, len(items), size)]
    with ThreadPoolExecutor(8) as pool:
        return [out for group in pool.map(lambda g: _job(app, cls, method, g), groups) for out in group]
