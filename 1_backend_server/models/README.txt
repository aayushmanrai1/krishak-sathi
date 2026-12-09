Put the two files made by 4_leaf_scan_model/train_crop_scan.py here:
  crop_scan.onnx
  crop_scan_labels.json
Until both are here, the Scan screen says "not ready" and the camera is never offered.

Optional (2 Dec 2026; replaced 3 Dec 2026 by a version with leaf miner, from 4_leaf_scan_model/export_tomato_v3/): the tomato-only model made by 4_leaf_scan_model/train_tomato_scan.py on lab AND field photos:
  tomato_scan.onnx
  tomato_scan_labels.json
When both are here and valid, a scan with crop = tomato uses this model; every other crop (and a scan without a crop)
still uses crop_scan. If they are missing or changed, tomato falls back to crop_scan.

9 Dec 2026 (night): tomato_scan.onnx replaced by a DINOv2 ViT-S/14 model (224 px, 87 MB) from
4_leaf_scan_model/export_tomato_v7_dino2/ (trained on 30,843 photos, tomato_work_v7). Leave-one-set-out on 8 places:
51 % right on a new place (the 3 Dec model: 44 % on the places it was measured on). sure_labels = healthy and yellow
leaf curl only. The 3 Dec model is kept in 4_leaf_scan_model/installed_backup_2026-12-09_before_dinov2/ (copy both
files back to undo).
