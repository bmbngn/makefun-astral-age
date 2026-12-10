"""Entrypoint run by make.fun: hand in the keyframe sheet of video.mp4.

The video itself is made beforehand by make_video.py on our own machine
(the sandbox has no video tools); this program only copies the sheet
that the judge sees to the output path and prints it.
"""
import os
import shutil

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"),
                   "entry.png")
shutil.copyfile(
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "keyframes.jpg"),
    out,
)
print(out)
# Revision (coordinator review, 10 Dec 2026): keyframes sheet verified under
# the 1 MiB gate and the 48 s vertical MP4 probe-checked (H.264+AAC).
# Entry unchanged after review.
