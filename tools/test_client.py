"""Проверка клиента без Blender: python tools/fake_host.py & python tools/test_client.py [порт]"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "addon", "xray_bridge"))
import client  # noqa: E402

port = int(sys.argv[1]) if len(sys.argv) > 1 else 47001
c = client.connect(port, wait=10)
print("hello:", c.hello())
lv = c.hello().get("levels") or [""]
c.request("stage", level=lv[0])
c.send("camera", pos=[0, 1.7, -6], dir=[0, -0.2, 1], up=[0, 1, 0], fov=60, near=0.2, far=300)
t = time.time()
for _ in range(10):
    w, h, mv, r = c.frame(640, 360)
    del mv
print("10 кадров 640x360: %.1f мс на кадр, shm=%s" % ((time.time() - t) * 100, r["shm"]))
print("status:", c.request("status"))
c.close()
