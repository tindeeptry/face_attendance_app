import cv2
import numpy as np
import glob
import os
import sys

sys.path.append('.')
from utils.config import EMBED_DIR, FACE_DIR, FACE_ALIGNMENT

OUTPUT_SIZE = FACE_ALIGNMENT["output_size"]

rec = cv2.face.LBPHFaceRecognizer_create()
rec.read(os.path.join(EMBED_DIR, 'lbph_model.xml'))
labels = open(os.path.join(EMBED_DIR, 'labels.txt'),
              encoding='utf-8').read().splitlines()

print('=' * 55)
print('KIEM TRA CONFIDENCE TUNG NGUOI')
print('=' * 55)

all_confs = []

for person in labels:
    person_dir = os.path.join(FACE_DIR, person)
    if not os.path.exists(person_dir):
        print(f'{person}: Khong tim thay thu muc!')
        continue

    imgs = [f for f in os.listdir(person_dir)
            if f.lower().endswith('.jpg')][:10]

    if not imgs:
        print(f'{person}: Khong co anh!')
        continue

    confs = []
    wrong = 0
    for fn in imgs:
        path = os.path.join(person_dir, fn)
        buf  = np.fromfile(path, dtype=np.uint8)
        img  = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if img is None:
            continue
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.resize(gray, OUTPUT_SIZE)
        lid, conf = rec.predict(gray)
        confs.append(conf)
        if labels[lid] != person:
            wrong += 1

    if confs:
        avg = sum(confs) / len(confs)
        mn  = min(confs)
        mx  = max(confs)
        all_confs.extend(confs)
        status = "OK" if wrong == 0 else f"SAI {wrong}/{len(confs)}"
        print(f'  {person:<25} TB={avg:6.1f}  Min={mn:6.1f}  Max={mx:6.1f}  [{status}]')

print('-' * 55)
if all_confs:
    overall_avg = sum(all_confs) / len(all_confs)
    overall_max = max(all_confs)
    print(f'  Trung binh toan bo : {overall_avg:.1f}')
    print(f'  Cao nhat           : {overall_max:.1f}')
    recommended = int(overall_avg * 1.15)
    print(f'\n  => Threshold hien tai : 130')
    print(f'  => Threshold de xuat  : {recommended}')
    print(f'\n  Sua trong utils/config.py:')
    print(f'  "threshold_lbph": {recommended},')
print('=' * 55)