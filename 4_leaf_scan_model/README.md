# Leaf scan model: how to train it (PROPOSED feature)

**Status (Nov 2026):** first model trained in Colab on 50 classes (11 crops), TEST accuracy 0.965, installed in `1_backend_server/models/`; the server loads it and answers a plain test picture (backend smoke test, 24 Nov 2026), but the Scan screen is NOT yet tried in a browser and no real leaf photo has been scanned. A second model adding **tea and coffee** (62 classes) is PROPOSED and not trained yet: Colab free GPU limit was reached; it will be retrained with 5 rounds and progress saving. Until it is installed, the Scan screen offers only the crops the installed model knows.

The app can only scan after YOU train the model once (about 1 to 2 hours, free) and copy two files into `1_backend_server/models/`.
Nothing here has been run on real data yet. Treat the first model as a test, not a finished feature.

## What you need
- A Google account (for Google Colab, free).
- The datasets below, downloaded and unzipped. **Keep each dataset's licence and give credit in your report.**

| Crops | Dataset | Licence |
|---|---|---|
| tomato, potato, capsicum (pepper), maize | PlantVillage: https://github.com/spMohanty/PlantVillage-Dataset | check the page you download from |
| cabbage, cauliflower, broccoli, turnip | "Comprehensive Vegetable Leaf Disease Image Collection": Deeya Ikteshad, Md. Iftekhar Rahman Likhan, Ifran - Al Rafi, MD Nasrul Islan khan, Md Asraful Sharker Nirob (Daffodil International University), Mendeley Data, 2025, DOI 10.17632/rh8c5tgg5k.1: https://data.mendeley.com/datasets/rh8c5tgg5k | CC BY 4.0 |
| brinjal | "Brinjal (Eggplant) or Solanum melongena Leaf Disease Image Dataset": Hasnain Ahmad, Gargy Roy, Md. Umaid Hasan (Daffodil International University), Mendeley Data, 2025, DOI 10.17632/6k94t3fydy.1: https://data.mendeley.com/datasets/6k94t3fydy and SLIF-Brinjal: https://data.mendeley.com/datasets/6yg6vktrc2 | CC BY 4.0 |
| chilli | "Chilli Leaf Disease Image Dataset for Classification and Early Diagnosis in Agriculture": Radoanul Arifen, S.M. Meriyan Islam (Daffodil International University), Mendeley Data, 2025, DOI 10.17632/tm3v4zmh7c.1: https://data.mendeley.com/datasets/tm3v4zmh7c | CC BY 4.0 |
| maize (more) | Maize Leaf Dataset: https://data.mendeley.com/datasets/sb4wwjs8bz | CC BY 4.0 |
| green beans | iBean (beans): https://huggingface.co/datasets/AI-Lab-Makerere/beans | MIT |
| tea (Tea 1: Tea Leaf Dataset, 6 classes) | Megha Gupta, Mendeley Data, 2025, DOI 10.17632/94fzcdz8gz.1: https://data.mendeley.com/datasets/94fzcdz8gz/1 (downloaded as `Tea 1.rar`, files nested inside; photos are augmented copies) | CC BY 4.0 |
| tea (Tea 2: algal leaf spot, brown blight, grey blight, red leaf spot, healthy) | Md Masum Billah, Saifuddin Sagor, Azmery Sultana, Mohammad Shorif Uddin (Daffodil International University, Jahangirnagar University), "Real-Life Dataset of Tea Plant Leaf Disease Classification", Mendeley Data, 2025, DOI 10.17632/rrff4vb35m.2: https://data.mendeley.com/datasets/rrff4vb35m/2 (downloaded as `Tea 2.zip`; contains duplicate folders, the script skips copies) | CC BY 4.0 |
| coffee (healthy, leaf rust, phoma) | Specioza Chelangat, Racheal Anirwoth, Kizito Najib Mayanja, Abubakhari Sserwadda (Soroti University), "A Machine Learning Dataset for Classification of Common Coffee Leaf Diseases in Uganda", Mendeley Data, 2025, DOI 10.17632/k36wnd6knb.1: https://data.mendeley.com/datasets/k36wnd6knb/1 (downloaded as `coffee 1.zip`; the page says rotation, flipping and brightness augmentation was applied) | CC BY 4.0 |

Do NOT use datasets that contain many artificially copied (augmented) pictures of the same photo: the test result would look better than it really is.

## Easiest way: use the notebook
Open `Krishak_Sathi_train_scan_model.ipynb` in Google Colab (colab.research.google.com > File > Upload notebook) and run the cells from the top. It downloads PlantVillage and beans by itself; you only download 3 Mendeley zips by hand. The manual steps below do the same thing.

## Steps (Colab, manual)
1. Open https://colab.research.google.com, New notebook, Runtime > Change runtime type > GPU.
2. Upload the `4_leaf_scan_model` folder and the unzipped datasets (Google Drive is easiest).
3. Collect the datasets into one folder (edit the paths):
   `python collect_dataset.py --out data --source plantvillage=/content/PlantVillage --source crop-condition=/content/vegetable --source condition-only:brinjal=/content/brinjal --source condition-only:chilli=/content/chilli --source beans=/content/beans`
   Read what it prints: skipped folders, and classes with very few images. Folder names differ between datasets; if something is skipped wrongly, tell me the folder names and I will fix the script.
4. Train: `python train_crop_scan.py --data data --out export --epochs 8`
   Read the "TEST accuracy" and the per-class list. Classes below about 0.7 are weak.
5. Download `export/crop_scan.onnx` and `export/crop_scan_labels.json` and put both into `1_backend_server/models/` on your Mac.
6. On your Mac, once: `cd 1_backend_server` then `.venv/bin/pip install onnxruntime numpy pillow`
7. Restart the app. The Scan screen should now work.

## Tomato-only model, trained on this Mac with field photos (2 Dec 2026)

Status: **Implemented and Tested** (leave-one-set-out on five photo sets, server test, backend tests and smoke test, 3 Dec 2026; see the results below). Installed: `export_tomato_v3` (11 labels). Leaf scan as a whole is
**Proposed** (supervisor list item 7 and 15).

Why: the all-crops model above got 0.965 on lab photos but only 1 of 3 real tomato photos from the web right
(`5_data_and_sources/tomato/scan_test_web/README.md`). A second, tomato-only model is trained on lab AND field photos.
The server uses it when the farmer picks Tomato on the Scan screen; every other crop keeps the all-crops model.
Its labels: the 10 PlantVillage tomato labels plus leaf miner (Tuta absoluta). Leaf miner was left out on 2 Dec 2026
and brought back on 3 Dec 2026, when two Bangladesh sets added leaf-miner photos from two more places (see below).

The photo sets, their licences and what is used from each: `5_data_and_sources/tomato/scan_datasets/README.md`.

Steps (Mac with Apple chip; about 1 hour in all, mostly waiting):

1. Once, a training-only Python environment (about 200 MB download, 1.0 GB on disk; kept apart from the server's `.venv`
   so the server stays small): `cd 4_leaf_scan_model` then
   `python3 -m venv .venv-train && .venv-train/bin/pip install torch torchvision onnx onnxruntime pyarrow pillow numpy`
0. The two Bangladesh Mendeley sets are one file per photo. Download them with the size shown first
   (`python3 -I download_mendeley_set.py jttrv2w27r 2 <folder> --list-only`, then again without `--list-only`); see
   `5_data_and_sources/tomato/scan_datasets/README.md`.
2. Collect the photos (reads the downloads in place, shrinks them, removes copies, makes the train/val/test split):
   `.venv-train/bin/python -I prepare_tomato_data.py --data ../5_data_and_sources/tomato/scan_datasets --out tomato_work_v3`
3. Leave-one-set-out: train five times, each time with one whole photo set left out, and test on it (8 rounds each,
   about 10 minutes each):
   `for s in netrokona_field pakistan_field plantdoc_web bangladesh_rachin_field bangladesh_hossain_field; do .venv-train/bin/python -I train_tomato_scan.py --work tomato_work_v3 --out loso_v3/$s --holdout $s --no-export --epochs 8 --per-epoch 6000 --compare ../1_backend_server/models; done`
   (The same loop with `--drop leaf_miner --out loso_v3_noleafminer/$s` tests the choice of leaving leaf miner out.)
4. Combine them: `.venv-train/bin/python -I leave_one_out_report.py --loso loso_v3` (writes `loso_v3/report.md` and the
   temperature and new-place accuracy for step 5). To compare with and without leaf miner on the same photos:
   `.venv-train/bin/python -I compare_loso_runs.py --work tomato_work_v3 --with loso_v3 --without loso_v3_noleafminer`
5. Final model on all sets, with those two numbers:
   `.venv-train/bin/python -I train_tomato_scan.py --work tomato_work_v3 --out export_tomato_v3 --temperature 1.4 --new-place-accuracy 0.43 --epochs 12 --per-epoch 8000 --compare ../1_backend_server/models`
6. Test the exported file through the server's own code, old and new model side by side:
   `cd ../1_backend_server && .venv/bin/python -I ../4_leaf_scan_model/evaluate_tomato_scan.py --work ../4_leaf_scan_model/tomato_work_v3 --new ../4_leaf_scan_model/export_tomato_v3 --old models`
7. Only if the new model is better AND not more often confidently wrong: copy `export_tomato_v3/tomato_scan.onnx` and
   `export_tomato_v3/tomato_scan_labels.json` into `1_backend_server/models/` and restart the server.
   (The 2 Dec 2026 model stays in `export_tomato_v2/` and can be copied back the same way.)

`tomato_work*/` (small copies of the photos) and the `*.pt` files can be deleted after training.

How the test is kept honest:
- Leave-one-set-out: the accuracy reported (and shown in the app) is for a whole photo set the model never saw.
- Exact copies are removed, and a training photo that looks almost the same as a test photo is dropped from training.
- Artificial copies (the Pakistan "Augmented Dataset" folder, 7,200 pictures) are never used.
- The Bangladesh healthy/diseased set, one Tuta farm and the 3 Wikimedia photos are never trained on.
- The confidence level ("temperature") is chosen on left-out sets, and each left-out result is scored with a
  temperature picked from the OTHER runs.

### What happened (2 Dec 2026)

First try (`export_tomato/`, not installed): Netrokona kept for testing only, leaf miner included. Much better than the
old model on photos like its training photos (Pakistan 28 → 82 %, PlantDoc 25 → 63 %), but on Netrokona, a place it had
never seen, only 27 % (old 20 %), and it said "likely" on 53 % of those photos while being right only 37 % of those
times. It called 790 of 1,991 Netrokona photos "leaf miner", because all its leaf-miner photos came from one Nigerian set.

Second try: Netrokona added to training, leaf miner left out, leave-one-set-out testing, temperature from left-out sets.

| Left-out set (never trained on) | photos | old model right | new model right | when "likely": old right / new right | new: "cannot tell" |
|---|---|---|---|---|---|
| Netrokona (Bangladesh fields) | 1,945 | 20 % | **39 %** | 33 % / **54 %** | 52 % |
| Pakistan fields | 550 | 22 % | **45 %** | 36 % / **85 %** | 63 % |
| PlantDoc (web photos) | 686 | 24 % | **45 %** | 36 % / **71 %** | 47 % |
| Bangladesh, healthy or not | 941 | 61 % | **87–93 %** | | |

New-place accuracy: **43 %** (average of the three). About twice the old model, and when it says "likely" it is right
far more often; but on a new place it is still wrong more often than right, and it says "cannot tell" for about half
the photos. Final model results: `export_tomato_v2/` and `5_data_and_sources/tomato/scan_test_web/README.md`.

### What happened (3 Dec 2026): two more Bangladesh sets, leaf miner back

Added: Rachin & Likhon (jttrv2w27r, 2,083 photos used) and Hossain et al. (93h9p62kg4, 2,044 photos used), both
CC BY 4.0, both with leaf-miner photos (807 and 489 after copies were removed). 19,408 photos in all (was 15,288).
Each photo was compared with the others of its set after flipping and turning; no artificial copies were found.

The installed (2 Dec) model was first tried on the two new sets, which it had never seen: 37 % and 15 % right, and on
about 12 % of all photos it was "likely" while opening the WRONG book page (it has no leaf-miner label, so a
leaf-miner leaf got a confident blight or curl answer).

Leave-one-set-out was run twice on the same photos, with and without the leaf-miner label (`compare_loso_runs.py`; the
run without leaf miner is also scored on the left-out leaf-miner photos, because a farmer with such a leaf still gets
an answer):

| Left-out set (never trained on) | photos | installed 2 Dec model | new, with leaf miner | new, without leaf miner |
|---|---|---|---|---|
| Netrokona (Bangladesh fields) | 1,938 | 39 % | 54 % | 65 % |
| Pakistan fields | 550 | 45 % | 50 % | 54 % |
| PlantDoc (web photos) | 686 | 45 % | 39 % | 43 % |
| Rachin (Bangladesh, new) | 2,083 | 37 % | 42 % | 38 % |
| Hossain (Bangladesh, new) | 2,044 | 15 % | 29 % | 27 % |
| **Average, all five** | | **36 %** | **43 %** | **46 %** |
| Wrong book page when "likely" (average) | | 5.0 % | **2.5 %** | 5.7 % |

(Installed model: its own leave-one-set-out result for the first three sets; for the two new sets, the installed file
itself, which never saw them.)

Chosen: **with leaf miner.** It beats the installed model on four of the five new places and halves the confident
wrong-page answers. Without leaf miner is three points more accurate but is confidently wrong more often than even the
installed model, which breaks the install rule in step 7. Weak points that stay: in a new place the model finds only
26–56 % of leaf-miner leaves, and it calls some other diseased leaves "leaf miner" (15 % of Netrokona answers, half of
the Hossain answers). PlantDoc web photos went down from 45 % to 39 %.
The new-place accuracy shown in the app is 43 %: the same number as on 2 Dec, but now measured on five places
instead of three, two of them harder.

### Copies between photo sets (found 3 Dec 2026, after v3 was installed)

`find_cross_set_copies.py` compared all 19,408 photos across sets with BioCLIP picture fingerprints. About 37 of the
550 Pakistan photos (7 %) are the same pictures as PlantDoc web photos (cropped, resized or watermarked, so the dHash
check missed them); 6 of those 37 carry a different disease name in the two sets. No other sets share photos.
So in the table above, Pakistan and PlantDoc each had some of their own pictures in training: their scores may be a
little flattered, estimated at most about 1 point on the 43 % average. Checked pair list: `tomato_pakistan_plantdoc_pairs.csv`.
Re-tested 3 Dec 2026 (19:23) without them (`--exclude ../5_data_and_sources/tomato/scan_datasets/excluded_copies.csv`, `tomato_work_v4`, `loso_v4/report.md`): Pakistan 50 → 49 %, PlantDoc 39 → 39 %, average **44 %** (was 43 %). So the copies did **not** flatter the score; the app keeps showing 43 % and the installed model is unchanged. The Hossain set moved 29 → 39 % between the two runs, so one set can swing about 10 points from run to run: treat 43 and 44 % as the same.

### 9 Dec 2026 (night): DINOv2 model, installed

Full story and all numbers: `IMPROVEMENT_PLAN_2026-12-08.md` section 7. In short: work folder `tomato_work_v7`
(30,843 photos), network DINOv2 ViT-S/14 at 224 px, leave-one-set-out on 8 places **51 %** (3 Dec model 43.6 % on its 5
places, DINOv2 52.8 % on the same 5), 85 web photos 47 % (old 41 %). Commands used:

```bash
# one left-out place (repeat for each place; about 15 minutes each on this Mac)
.venv-train/bin/python -u -I train_tomato_scan.py --work tomato_work_v7 --out loso_v7_dino2/<place> --holdout <place> \
  --epochs 8 --per-epoch 6000 --batch 24 --lab-share 0.3 --balance-sources --workers 4 --eval-workers 2 \
  --eval-batch 32 --arch timm:vit_small_patch14_dinov2.lvd142m --size 224 --lr 2e-5 --warmup-rounds 1 --no-export
.venv-train/bin/python -I leave_one_out_report.py --loso loso_v7_dino2      # temperature 1.23, new-place accuracy
.venv-train/bin/python -I sure_labels_check.py loso_v7_dino2 1.23          # sure_labels
.venv-train/bin/python -I compare_places.py loso_v5 loso_v7_dino2          # place by place
# the final model: the same without --holdout and --no-export, then the temperature from the report
.venv-train/bin/python -I reexport_with_temperature.py export_tomato_v7_dino2 1.23
```

Without `--warmup-rounds 1` and with a higher learning rate (5e-5) DINOv2 forgot what it knew in round 2 (training
accuracy fell from 47 % to 31 %). New options in `train_tomato_scan.py`: `--arch`, `--lr`, `--warmup-rounds`,
`--freeze-blocks`, `--leave-out SOURCE:LABEL`, `--checkpointing`.

## Crop check experiment: which crop is in the photo? (3 Dec 2026, Proposed, not in the app)

Why: the Scan screen trusts the crop the farmer picks. With Tomato picked, a chilli leaf goes to the tomato model and gets
a tomato disease (found by the student on a phone). An automatic crop check would catch that.

1. The all-crops model cannot do it: on 2,727 real tomato field photos it said "tomato" for **1 %** (mostly chilli and
   brinjal), because its only tomato photos were lab photos.
2. BioCLIP (a ready-made model for living things, `imageomics/bioclip`, MIT licence, 598.6 MB, kept in `bioclip/`),
   with no training, choosing among 20 crop names: real tomato leaves were named tomato only 15–45 % of the time
   (often potato or turnip). Asked only "tomato or not", letting most chilli through as "not tomato" still turned
   away about 4 in 10 real tomato leaves. Not good enough.
3. BioCLIP plus a small last layer trained on our photos (`crop_check_experiment.py`):

| Test | Result |
|---|---|
| A whole tomato photo set left out: its leaves accepted as tomato | 87–100 % (Netrokona 87 %, lab 91 %, the rest 97–100 %) |
| A crop left out of training entirely: its leaves wrongly accepted as tomato | chilli 70 %, coffee 85 %, turnip 33 %, tea 22 %; cabbage, broccoli, cauliflower 0–1.5 % |
| Every crop taught, half of each other crop held back (same photo set, optimistic) | 0–1.4 % wrongly accepted (chilli 0 %) |

Meaning: it recognises tomato well, and it rejects a crop **once it has been shown that crop**, but a crop it has
never seen often passes as tomato. A real crop check therefore needs photos of every crop farmers in Ilam and Jhapa
may photograph, ideally from two or more photo sets each so it can be tested honestly.

4. **More photo sets (3 Dec 2026, afternoon).** Downloaded with the student's approval (list and sizes in
   `5_data_and_sources/crop_check/README.md`): leaf sets for potato, cauliflower, radish, pea, cucumber, maize (2),
   beans (2), pumpkin and brinjal, and iNaturalist photos for 26 crops (`download_inaturalist.py`). Checks before use:
   - **Wrong plants in the iNaturalist download.** iNaturalist's name search also returned related plants:
     rapeseed (*Brassica napus*) under both cabbage and turnip, lemons and other citrus under mandarin, runner beans
     under beans, even insects named "cucurbitae" under pumpkin. `check_inaturalist_taxa.py` asked iNaturalist for the
     plant name of every observation and marked the wrong ones in `credits.csv` (newer names for the same plant, such
     as *Sicyos edulis* for chayote, count as the same plant): **5,856 of 6,706 kept**; citrus keeps only 10.
     `download_inaturalist.py` now skips such observations itself.
   - **Copies between sets.** BioCLIP fingerprints of the 300 photos used per set: no photo of one crop's set
     appears in another crop's set (after the fix above). Inside some sets there are near-identical shots (burst
     photos of one plant in the cabbage, cauliflower and turnip sets of `vegetable.zip`, some in coffee); these do
     not affect the test below, because a set is always left out whole. Found on the way: the Pakistan and PlantDoc
     tomato sets share about 37 photos (see "Copies between photo sets" above).
   - All zips open without errors; the second maize zip's photo names are camera names, not made-up pictures.

   Test (`crop_check_all_crops.py`, report `crop_check_report.md`; the run without iNaturalist is
   `crop_check_report_no_inat.md`): 53 photo sets, 14,270 photos, 26 crops; each set left out in turn. On the leaf
   photo sets (what a farmer would photograph):

| Left-out leaf set | called "tomato": leaf sets only | with iNaturalist added |
|---|---|---|
| Tomato sets (10 sets, 2,403 photos): accepted as tomato | 91 % (sure: 84 %) | 86 % (sure: 76 %) |
| Other crops (18 sets, 5,161 photos): wrongly called tomato | 22 % (sure: 14 %) | **14 %** (sure: 8 %) |
| potato (Indonesia) | 72 % | 32 % |
| pea (India) | 63 % | 14 % |
| pumpkin (Bangladesh) | 30 % | 10 % |
| radish (Bangladesh) | 25 % | 20 % |
| **chilli** (Bangladesh) | 49 % | **52 %** |
| **brinjal** (Bangladesh) | 66 % | **58 %** |
| coffee (Uganda) | 30 % | 33 % |
| turnip (`vegetable.zip`) | 18 % | 12 % |
| beans (2 sets), maize (2), cabbage family (4), cucumber, tea | 0–8 % | 0–3 % |

   ("sure" = called tomato with 60 % or more. The report's line "never seen: 0.6 %" is about iNaturalist sets of
   crops that have no other set, mostly whole plants and fruit, so it says little about leaf photos.)

   Meaning: iNaturalist photos (mostly whole plants, fruit and flowers) taught it potato, pea and pumpkin leaves fairly
   well, but **not chilli or brinjal**: a chilli leaf from a place whose chilli leaves it has not seen is still called
   tomato about half the time. Those two need a second set of real **leaf** photos (for example the chilli set
   wzc6r6w5w5 and a brinjal set from the "larger sets" list), and in the end photos from Ilam and Jhapa. Adding more
   crops also made it turn away more real tomato leaves (91 → 86 %), so in the app it could only be a gentle warning
   ("this may not be a tomato leaf"), never a block. Status: **Proposed** (needs supervisor approval); **Tested** as
   above on 3 Dec 2026 (leave-one-set-out on this Mac); **not built into the app**.

## Problems met while training (so the next run goes smoothly)
- Some archives contain more archives inside (Tea 1 has six `.rar` files). Unpack them before collecting, or tea classes are silently missing.
- A few coffee photos are unreadable (about 100). Remove unreadable images before training or training crashes.
- Colab free GPU can disconnect or run out of daily limit. Keep the tab open and the computer awake. `train_crop_scan.py --ckpt <file on Drive>` saves progress after every round and resumes next time.
- Only 3 of the 8 requested crop groups beyond the first model have data so far; fruit and tuber photos, kodo millet, chayote and spinach are still PROPOSED (no dataset downloaded).

## Honest limits (put these in your report)
- The Pakistan tomato set shares about 37 photos with PlantDoc (web photos), 6 of them with a different disease name; the
  re-test without them gave 44 % (43 % before), so the score was not flattered (see above).
- Tea 1 and the coffee set contain augmented copies (the dataset pages say so), so tea and coffee test scores will look better than real field photos.
- Photos come from Bangladesh, Sri Lanka and lab settings, not Ilam. Real accuracy will be lower than the test number.
- The app shows "possible problem" guesses with a confidence level and never a diagnosis.
- Improve it later by collecting your own labelled photos with local farmers or the agriculture office.
