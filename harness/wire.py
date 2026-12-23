import base64
import json


# photos travel as JSON between the harness and Modal's Lambda: bytes become {"b64": ...}
def pack(x):
    return json.dumps(x, default=lambda b: {"b64": base64.b64encode(b).decode()}).encode()


def unpack(data):
    return json.loads(data, object_hook=lambda d: base64.b64decode(d["b64"]) if d.keys() == {"b64"} else d)
