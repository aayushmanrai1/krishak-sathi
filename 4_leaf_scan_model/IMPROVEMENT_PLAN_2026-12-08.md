# Tomato leaf scan: why it says "Septoria" too often, and how to improve it (8 Dec 2026)

Leaf scan: **Proposed** (needs supervisor approval). This plan was written after the 10-web-photo test
(`5_data_and_sources/tomato/scan_test_web/test_10_photos_2026-12-08/`). Every number below was measured on this Mac on
8 Dec 2026 with `sure_labels_check.py` (same folder) from the saved scores of the leave-one-set-out runs (`loso_v3/`):
each photo set was left out of training, then tested. Those are **7 301 field photos the model never trained on**.

## 1. What we found

| What | Number |
|---|---|
| Right top guess on the 7 301 held-out field photos | 42 % |
| Times the model said Septoria / photos that really were Septoria | 402 / 233 (said 1.7 times too often) |
| Septoria answers that were right | 44 % |
| "Fairly sure" (60 % or more) Septoria answers that were wrong | 69 of 163 |
| What the photo really showed when it said Septoria (wrongly) | early blight 69, bacterial spot 63, leaf mould 28, late blight 21, healthy 20 |
| 10 web photos (8 Dec 2026): Septoria as top guess | 6 of 10 (3 of them wrong, all three "fairly sure") |

Septoria is not the only problem. "Fairly sure" answers per disease on the held-out photos:

| Disease the model named | "Fairly sure" answers | Right |
|---|---|---|
| Yellow leaf curl virus | 497 | 95 % |
| Healthy | 605 | 86 % |
| Late blight | 62 | 76 % |
| Leaf mould | 41 | 71 % |
| Septoria leaf spot | 163 | 58 % |
| Leaf miner | 239 | 48 % |
| Bacterial spot | 111 | 40 % |
| Early blight | 300 | **31 %** |
| Mosaic virus, spider mites | 3 | 0 % |

## 2. Why it happens (plain English)

1. **The spot diseases look alike.** Septoria, early blight, bacterial spot, target spot and leaf mould all make spots
   on leaves. The differences are small: spot size, rings, a yellow edge, tiny black dots inside the spot. The model
   shrinks every photo to 224 × 224 pixels, so in a photo of a whole plant those details disappear.
2. **Too few field photos of the weak diseases, from too few places.** Septoria has 233 field photos, from only two
   sets (Pakistan, PlantDoc). Target spot has **no** field photos at all (only lab photos), mosaic virus 55, spider
   mites 301 and never right. The lab photos (PlantVillage, 10 839 of 19 400) are single leaves on a plain table and do
   not look like a farm.
3. **Shortcut learning.** When a disease's photos come mostly from one source, the model can learn the *look of the
   source* (web-style close-ups of a spotted leaf, like PlantDoc and Wikimedia) instead of the disease. That is why the
   web photos were called Septoria so often.
4. **Wrong labels in the training data.** On 8 Dec 2026 a university early-blight slide turned out to be in PlantDoc
   labelled *late blight*. Web-collected sets have such mistakes; the model learns them.
5. **Confidence is not checked per disease.** One temperature and one 60 % line are used for all diseases, but 60 %
   means 95 % right for leaf curl and 31 % right for early blight.

## 3. How to fix it, in order

### Step 1: "fairly sure" only for diseases that earned it (quick, no retraining) - done 8 Dec 2026, see section 6
The app may say "fairly sure" only for diseases that were right at least 75 % of the time (with at least 30 answers)
when "fairly sure" on the held-out photos: **healthy, late blight, yellow leaf curl virus**. For every other disease
the best it can say is "not very sure". Measured honestly (each held-out set judged by a list chosen on the other
four): "fairly sure" answers right **70 % → 79 %**, but fewer of them (2 021 → 833). The list is stored with the model
(`sure_labels` in `tomato_scan_labels.json`), so a retrained model gets its own list.

### Step 2: better photos from farmers (app text only)
Photo tips on the scan screen: one leaf filling the frame, in daylight, sharp, no hand or soil filling the picture,
and a second photo of the underside for mould. These are photo tips, not farming advice, so they need no book.

### Step 3: more and better field photos (days; needs downloads and the student's own photos)
- Field photos for the weak diseases: Septoria, target spot (none yet), leaf mould, bacterial spot, mosaic, spider
  mites. Places to look: Mendeley Data and similar open sets with a clear licence; iNaturalist "research grade"
  observations of *Septoria lycopersici*, *Passalora fulva* (leaf mould), *Corynespora cassiicola* (target spot) with
  CC licences.
- **Best of all: our own photos from Ilam and Jhapa**, labelled by the local agriculture office or a plant protection
  officer. Even 30–50 per disease, kept only for testing, would show how the model does where it will be used.
- Clean the labels: look again at PlantDoc and Pakistan photos of the spot diseases and drop doubtful ones.
- Every new photo: record source, author, licence, and run the copy check (`web_photo_copy_check.py`).

### Step 4: train more carefully (hours on this Mac per run)
- **Balance by disease and by source**, so no disease is learned from one source only and lab photos count less.
- **Bigger input** (for example 384 × 384 instead of 224) or training on leaf close-ups, so small spots stay visible.
- **Stronger changes during training**: blur, light, JPEG quality, random crops, different backgrounds.
- **Label smoothing**, so the model is less sure when the labels are noisy.
- Diseases without enough field photos (target spot, mosaic, spider mites): leave them out of the "fairly sure" list,
  or merge them into a "leaf spot (several look alike)" answer, until real field photos exist.
- Keep the leave-one-set-out test and the 10 web photos as **untouched test sets** (never train on them).

### Step 5: measure every new model the same way
Report: leave-one-set-out accuracy; per disease, how often "fairly sure" is right; how often a wrong book page would
open; the 10 web photos; the confusion table (what it says vs what it is). Install a new model only if it beats the
installed one on these. Target: every disease in the "fairly sure" list right at least 75–85 % of the time.

## 4. What to avoid (so this does not happen again)
- Do not judge the model on lab photos (0.989 on lab photos, 43 % on new places).
- Do not test on photos from a set that was used in training; leave whole sets out.
- Do not let copies slip in: run the copy check (hash and BioCLIP) on every new photo set.
- Do not choose thresholds or the "fairly sure" list on the same photos you report; choose on some sets, test on others.
- Do not add a disease whose photos come from one source only, or only from the lab, and then trust its answers.
- Do not use photos without a clear licence, or web photos whose label you cannot trust.
- Do not link a scan label to a book page unless the book really covers that disease.

## 5. Advice in the app (cause, what to do, what to avoid)
Project rule: **all farming advice comes only from a verified book with page numbers**, checked row by row by the
admin. We do not write disease advice ourselves.

| Scan label | Book page | What the book page already shows |
|---|---|---|
| Early blight, late blight | T1 Blight | symptoms, cause (as printed), damage, care, biological options, medicines with doses as printed, safety |
| Mosaic virus | T2 | same fields |
| Yellow leaf curl virus | T3 Leaf curl virus | same fields |
| Leaf miner (Tuta absoluta) | T8 | same fields |
| Septoria, leaf mould, bacterial spot, target spot, spider mites | **none** | "The book has no advice for this one" |

- The book's "care" text already contains the measures and what to avoid (for example "collect and burn sick plants").
  The scan result could show the book's cause and care in short **inside the result**, with the full page one tap away.
  No new advice is written; only the book's text is shown.
- **None of the 8 rows is published yet** (they are drafts). Farmers see nothing until the admin checks each row against
  the book and publishes it. This is the first thing to do for advice.
- For Septoria, leaf mould, bacterial spot, target spot and spider mites, a **second verified source** is needed (for
  example a Nepal government plant protection booklet with page numbers). That is a new source: **Proposed**, needs
  supervisor approval, then rows loaded as drafts and checked by the admin like the Koshi diary rows.

## 6. Done on 8 Dec 2026
Step 1. `sure_labels` = healthy, late blight, yellow leaf curl virus, in `1_backend_server/models/tomato_scan_labels.json`
(and `export_tomato_v3/`); `verdict()` in `app/scan_engine.py` uses it; a labels file whose list names a label the model
does not have is refused. Backend unit tests: 449 passed (3 new). On the 10 web photos: "fairly sure" once (late blight,
right) instead of 5 times with 3 wrong; the right Septoria answer (photo 05, 77 %) is now "not very sure" too.
**The guesses themselves did not change**: the model still names Septoria first too often. Only retraining with better
field photos (steps 3 and 4) changes that. The list was chosen from the leave-one-set-out models (same recipe as the
installed model, not the installed model itself).

Step 3, part 1 (evening). Two more open field sets, downloaded with the student's permission (details, licences and
label problems: `5_data_and_sources/tomato/scan_datasets/README.md`):
- Ghana CCMT: Septoria 2,279, healthy 462, leaf curl 496. Its Septoria labels look mixed by eye (about a third look
  like early blight or leaf mould), so the test below decides whether it helps.
- Pirojpur, Bangladesh: bacterial spot 58, Septoria 77, mosaic 47, leaf curl 214, healthy 270. 62 pictures the authors
  filed under two diseases are left out.
- New work folder `tomato_work_v5`: 23,265 photos (was 19,362). The old sets are exactly as before (checked per set,
  disease and split). BioCLIP copy check: no copies between the new sets and the old ones.
- Target spot still has no field photos at all (lab only).

Step 4, part 1. `train_tomato_scan.py` got: `--size` (320 px instead of 224), `--lab-share` (0.3 instead of 0.4),
`--balance-sources` (every field set of a disease counts the same, small sets pooled, so one big set cannot decide what a
disease looks like), and memory settings (`--workers`, `--eval-workers`, `--eval-batch`). At 320 px a batch of 48 needs
about 9 GB and made this 16 GB Mac swap until it stalled; a batch of 24 runs at about 26 s per 960 photos. A short test
run exported an ONNX model that matches PyTorch (largest difference 0.0000036) and records `input_size: 320`, which the
server already reads.

Leave-one-set-out with the new recipe and data (`loso_v5/`, 7 places: the 5 old ones plus Ghana and Pirojpur), started
8 Dec 2026, about 30 minutes per place:

    .venv-train/bin/python -u -I train_tomato_scan.py --work tomato_work_v5 --out loso_v5/<place> --holdout <place> \
      --no-export --epochs 8 --per-epoch 6000 --batch 24 --size 320 --lab-share 0.3 --balance-sources \
      --workers 4 --eval-workers 2 --eval-batch 32 --compare ../1_backend_server/models

Result (finished 9 Dec 2026, 00:05; `loso_v5/report.md`, `compare_places.py loso_v4 loso_v5`):

| Left-out place | photos | loso_v4 | loso_v5 |
|---|---|---|---|
| Bangladesh, Hossain | 2,044 | 38.8 % | 35.5 % |
| Bangladesh, Rachin | 2,083 | 39.0 % | 43.4 % |
| Netrokona | 1,938 | 52.2 % | 60.3 % |
| Pakistan | 511 | 49.1 % | 53.0 % |
| PlantDoc (web) | 679 | 39.0 % | 46.2 % |
| **average of these 5** | | **43.6 %** | **47.7 %** |
| Ghana (new) | 3,237 | – | 26.6 % |
| Pirojpur (new) | 666 | – | 42.5 % |
| **average of all 7** | | | **44 %** |

- Septoria is named less often and more correctly: on the 5 old places 274 times instead of 360 (217 real), right
  48 % instead of 43 % of the time.
- The new weak point is **early blight**: named 2,895 times on the 7 places, only 1,315 real, right 14 %. Most of it is
  Ghana: of its 2,279 "Septoria" photos the model calls 990 early blight and only 222 Septoria (10 %). That fits what was
  seen by eye before the test (many Ghana "Septoria" leaves look like early blight).
- With the `sure_labels` rule (healthy, late blight, yellow leaf curl; each place judged by a list chosen on the other
  places), the app says "fairly sure" for 1,209 of 11,158 photos (11 %) and is right **93 %** of those times. This is
  NOT the overall accuracy: most photos get "not very sure" or "cannot tell".

## 7. Night of 8–9 Dec 2026: more data, a stronger network, an online test of 85 photos

The student asked for at least 80 % accuracy and left the work running overnight. Everything below was run on this Mac
by Claude between 23:00 and 06:00. **80 % on places the model never saw was not reached** (numbers below).

### More data (`tomato_work_v7`, 30,843 photos)
- Added three open sets (details in `5_data_and_sources/tomato/scan_datasets/README.md`): TLID (Brazil greenhouse
  leaves cut out on grey), Maharashtra (106 farm photos), PlantCity (Pakistan, 1,148 field photos after removing 2,027
  turned and mirrored copies).
- Copy check (BioCLIP ≥ 0.90): 121 look-alike pairs, all checked by eye on sheets: different plain green leaves, no
  real copies.
- Looked at and not used: bpfd9cns5g (Roboflow copies, disease names missing), Tomato-Village (no licence), Hugging
  Face re-uploads of PlantVillage.

### Same network (EfficientNet-B0, 320 px), v5 data vs v7 data, 3 left-out places
| Left-out place | v4 recipe | v5 | v7 |
|---|---|---|---|
| PlantDoc (web) | 39.0 % | 46.2 % | 43.3 % |
| Netrokona | 52.2 % | 60.3 % | 57.0 % |
| Pakistan | 49.1 % | 53.0 % | 56.0 % |
| average | 46.8 % | 53.2 % | 52.1 % |

More photos alone did not help on average. Netrokona's early blight (single leaves on a white sheet) is almost always
called bacterial spot (about 300 of 486 photos) whatever the data: the model seems to link "picked leaf on a plain
background with dark spots" to bacterial spot.

### A stronger picture network: DINOv2 (small, 224 px)
`train_tomato_scan.py` can now train other networks (`--arch timm:<name>`, `--lr`, `--warmup-rounds`). Speed test on
this Mac (seconds per step of 24 photos): EfficientNet-B0 320 px 0.43, ConvNeXt-nano 288 px 0.63, EfficientNetV2-B3
288 px 0.42, **DINOv2 ViT-S/14 224 px 0.36**. DINOv2 (Meta, 2023, Apache 2.0 licence) was trained on 142 million
pictures without labels and is known to cope well with unfamiliar photos.

First try (learning rate 5e-5, no warm-up) collapsed in round 2 (training accuracy fell from 47 % to 31 %) and was
stopped. With learning rate 2e-5 and one warm-up round it trained smoothly.

| Left-out place | EfficientNet-B0, v7 | **DINOv2, v7** | both averaged |
|---|---|---|---|
| PlantDoc (web) | 43.3 % | **51.1 %** | 49.6 % |
| Netrokona | 57.0 % | **62.8 %** | 60.8 % |
| Pakistan | 56.0 % | **62.8 %** | 62.4 % |
| average | 52.1 % | **58.9 %** | 57.6 % |

DINOv2 names Septoria more often again (306 times on these places, 217 real, right 53 %), so the `sure_labels` rule
stays important. Exported to ONNX it matches PyTorch (largest difference 0.000006), takes about 39 ms per photo on this
Mac's CPU and the file is 87 MB (EfficientNet-B0: 16 MB).

Leaving out Ghana's 2,279 doubtful "Septoria" photos (`--leave-out ghana_ccmt_field:septoria_leaf_spot`) did not help
DINOv2 on PlantDoc (49.0 % instead of 51.1 %; Septoria named about as often), so that test was stopped after one place.

### DINOv2 on all 8 places (`loso_v7_dino2/report.md`, `compare_places.py loso_v5 loso_v7_dino2`)
| Left-out place | photos | v5 (EfficientNet-B0) | **DINOv2** |
|---|---|---|---|
| Bangladesh, Hossain | 2,044 | 35.5 % | 36.5 % |
| Bangladesh, Pirojpur | 666 | 42.5 % | 54.5 % |
| Bangladesh, Rachin | 2,083 | 43.4 % | 50.6 % |
| Ghana | 3,237 | 26.6 % | 33.1 % |
| Netrokona | 1,938 | 60.3 % | 62.8 % |
| Pakistan | 511 | 53.0 % | 62.8 % |
| Pakistan, PlantCity | 1,148 | – | 54.1 % |
| PlantDoc (web) | 679 | 46.2 % | 51.1 % |
| **average** | | 43.9 % (7 places) | **50.7 %** (8 places; 50.2 % on the same 7) |

On the 5 places the 3 Dec model was measured on: **52.8 %** (3 Dec recipe 43.6 %).
- Temperature that fits the left-out places best: 1.23 (middle of 0.95–1.6). The final model was exported again with it
  (`reexport_with_temperature.py`; the guesses do not change, only how sure they sound).
- `sure_labels` from these runs: **healthy and yellow leaf curl only**. Late blight was right only 55 % of the times it
  was "sure", so it left the list. With the rule, "fairly sure" on 19 % of photos, right **89.8 %** of those times (each
  place judged by a list chosen on the other places).
- Still weak everywhere (8 places together): bacterial spot (named 1,597 times, right 11 % of those times; 22 % of the
  real ones found), early blight (right 20 % when named, 28 % found), spider mites (3 % found), mosaic (2 % found).
  Best: healthy (90 % found), yellow leaf curl (65 %), leaf mould (59 %), late blight (52 %). Hossain stays at 36 %: its bacterial spot is mostly called early blight and its
  spider mites almost never found.

### Online test of 85 photos (`5_data_and_sources/tomato/scan_test_web/test_100_photos_2026-12-08/README.md`)
171 photos from Wikimedia Commons and iNaturalist, chosen by fixed rules; 86 left out by a leaf check by eye (whole
plants, fruit, insects, ...) and a copy check against all 30,843 photos of `tomato_work_v7` (5 were already in our sets).

| Model | right (of 85) | truth in top 3 | "fairly sure" |
|---|---|---|---|
| 3 Dec model (installed until 9 Dec) | 35 (41.2 %) | 50 (59 %) | 4, one wrong (early blight called late blight: a wrong book page) |
| DINOv2 (installed 9 Dec) | **40 (47.1 %)** | **62 (73 %)** | 3, all right |

### Installed (9 Dec 2026, about 03:35)
`export_tomato_v7_dino2/` → `1_backend_server/models/` (SHA-256 `b8d956b091a6…`, 87 MB, input 224 px, temperature
1.23, `test_accuracy` 0.51, `sure_labels` healthy + yellow leaf curl). The 3 Dec model is kept in
`installed_backup_2026-12-09_before_dinov2/`. Backend unit tests: 449 passed. Server restarted with
`start_krishak.sh`; smoke test against Atlas: **310 passed, 0 failed** (all 10 scan checks). Not yet checked in a browser
or on a phone.

### A larger network: DINOv2 ViT-B, and the two averaged (9 Dec 2026, 02:00–06:00)
ViT-B (`timm:vit_base_patch14_dinov2.lvd142m`, Apache 2.0, 86 M weights, 4× the small one) at 224 px. Training all of
it did not fit well in 16 GB, so its first 6 of 12 blocks stay as pre-trained (`--freeze-blocks 6`, new option);
learning rate 2e-5 with 1 warm-up round, the same as the small one. About 31 minutes per left-out place.
"Averaged" means both models look at the photo and their percentages are averaged (`make_ensemble.py`, new; one ONNX
file of 430 MB that holds both).

Left-out places measured so far (`compare_places.py loso_v7_dino2 loso_v7_vitb loso_v7_dino2+loso_v7_vitb`):

| Left-out place | small (installed) | large | averaged |
|---|---|---|---|
| netrokona_field | 62.8 % | 60.5 % | **63.2 %** |
| pakistan_field | 62.8 % | 65.6 % | **66.9 %** |
| plantdoc_web | 51.1 % | 53.6 % | **54.6 %** |
| bangladesh_rachin_field | **50.6 %** | 47.8 % | **50.6 %** |
| bangladesh_hossain_field (hard) | 36.5 % | **38.9 %** | 38.5 % |
| ghana_ccmt_field (the hardest) | **33.1 %** | 28.5 % | 32.0 % |
| average of these 6 | 49.5 % | 49.1 % | **51.0 %** |
| all 9,489 photos of these 6 places counted together | 45.3 % | 43.7 % | **45.9 %** |

(The Ghana run was paused at 06:10 on the student's request and run again from the start at 06:40–07:06.)
The 2 smallest places (pirojpur, plantcity) were not run for the large model.

Online test of 85 photos: small 40, large 40, **averaged 44 (51.8 %)**; average of per-disease accuracy 36.4 %, 43.5 %,
**46.2 %**. "Fairly sure" (healthy and leaf curl only, temperature 1.23 for each model) on the 6 places: small 1,830
answers right 94.0 %, averaged 1,729 answers right 96.0 %, so the rule still holds. Speed on this Mac's CPU (while a
training run was using the GPU): small 29 ms per photo, averaged 124 ms; memory under 700 MB.

The large model alone is not clearly better than the small one. Averaging the two gains 1.5 points on
average over 6 places (0.6 points when every photo counts the same), and it is worse on the hardest place (Ghana,
32.0 % vs 33.1 %). **Decision (9 Dec 2026, 07:10): not installed.** The small model stays: the gain is too small for a
model 4× slower and 5× larger, and the rule set before the Ghana run was "install only if it does not lose there".
`export_tomato_v7_ensemble/` and `export_tomato_v7_vitb/` are kept in case they are wanted later.

### Honest summary for the student
- **Not reached: 80 % on a new place.** The best model gets about 51 % on average on a whole photo set from a place it
  never trained on (36–63 % depending on the place), and 47 % on 85 online photos.
- It is right **83 %** of the time on held-back photos from the **same** places it trained on (2,079 field photos). That
  is the easier test: same farms, cameras and backgrounds. A farmer in Ilam is a "new place", so 51 % is the number to
  quote.
- When the app says "fairly sure" (healthy or yellow leaf curl only), it was right about 90 % of the time on new places.
- What would help most next: **our own labelled photos from Ilam and Jhapa** (even 50–100 per disease, checked by a
  plant doctor), a larger network (ViT-B; tried above: only +1.5 points when averaged with the small one, not installed), and a leaf finder that crops the leaf before the
  scan.

## 8. 9 Dec 2026 (morning): 20 tomato problems of Koshi Province, online test
Problems from the Koshi Province agriculture diary 2083 (Ilam and Jhapa are in Koshi Province) and Nepal studies;
59 usable open photos for 15 of the 20 (`5_data_and_sources/tomato/scan_test_web/test_ilam_jhapa_20_problems_2026-12-09/README.md`).
Installed model: **12 of 25 right (48 %)** on the 6 problems it knows; on 34 photos of 9 problems it does not know it
never said "fairly sure" but named Septoria 13 times. What this adds to the plan:
- **Tuta absoluta** blotch mines were not recognised (0 of 4), although training already had Tuta-type leaf-miner
  photos (TLID Brazil greenhouse, about 2,000; Nigeria farms, 172). Corrected 9 Dec: an earlier version of this line
  said the training leaf-miner photos were mostly snake-like fly mines; that was wrong. See section 9.
- Many problems farmers in the pilot area meet (bacterial wilt, root-knot, fruit borer, caterpillars, whitefly, aphids,
  powdery mildew) are not in the model at all. Either the app says plainly which problems the scan can and cannot
  recognise, or these need labelled photos; open photos of them on tomato are very few (5 problems had none).

## 9. 9 Dec 2026 (midday): retrained with Tanzania Tuta absoluta photos, not installed
The student asked to retrain with Tuta absoluta photos. New open set: Rubanga et al. (2020), Zenodo 4305416, CC BY 4.0,
net-house plots in Arusha, Tanzania (`5_data_and_sources/tomato/scan_datasets/tanzania_tuta_zenodo4305416/`, fetched
by `fetch_tanzania_tuta.py`): all 2,005 Tuta photos and every 3rd healthy photo (892), split by plant
(`prepare_tomato_data.py`). Work folder `tomato_work_v8` = v7 unchanged + 2,897 Tanzania photos. Same network and
settings as the installed model (DINOv2 ViT-S, 224 px, 8 rounds). Candidate: `export_tomato_v8_dino2/` (sure_labels
copied from the installed model). Copy check of the online test photos against the Tanzania photos: none (highest
similarity 0.83).

| Test | Installed (v7) | With Tanzania Tuta (v8) |
|---|---|---|
| Tuta photos from iNaturalist (85-photo and 20-problem tests) | 3 of 15 | 3 of 15 |
| Tuta, Nigeria test farm (Kukareta, never trained on) | 35 of 53 | 32 of 53 |
| Tuta, new Tanzania plants (same net-house as training) | – | 172 of 200 |
| 3 new places, leave-one-set-out (PlantDoc, Netrokona, Pakistan) | 58.9 % | 58.7 % |
| 85 online photos | 40 (47.1 %) | 44 (51.8 %) |
| 20-problem test, problems the model knows | 12 of 25 | 13 of 25 |
| held-back photos of the sets it trains on (all but Tanzania) | 75.7 % | 76.2 % |
| said "leaf miner" on those held-back photos / right | 497 / 339 | 440 / 325 |

**Decision: not installed.** Tuta from other places was not recognised better (the Tanzania photos are young plants
seen from above in a net-house; farmers' photos are close-ups of single mined leaves on grown plants), and the new
places did not improve (58.7 % vs 58.9 %). The +4 online photos and fewer false "leaf miner" answers are small and may
be chance between two training runs. What would help Tuta: close-up photos of mined tomato leaves from farms like ours;
online there are only the 17 open iNaturalist photos, all kept for testing.

## 10. 9 Dec 2026 (afternoon): "try again to reach 80 %", first results (paused at 17:00, not finished)
Nothing installed. Left-out-place accuracy, same DINOv2 ViT-S recipe as the installed model unless said otherwise:

| Idea | PlantDoc | Netrokona | Pakistan | 3-place average |
|---|---|---|---|---|
| installed recipe (224 px) | 51.1 % | 62.8 % | 62.8 % | 58.9 % |
| first 4 of 12 blocks kept as pretrained (`--freeze-blocks 4`, `loso_v7_frz4`) | 52.1 % | 63.9 % | 63.4 % | 59.8 % |
| sharper photos, 336 px (`loso_v7_px336`, about 40 min a place) | 52.3 % | 66.2 % | 65.6 % | **61.3 %** |

- Each photo looked at 4 ways (as is, mirrored, upside down, both; `tta_eval.py`) with the installed recipe, all 8
  places: 50.7 % → 51.5 %. On the 336 px PlantDoc model: 52.3 % → 53.0 %.
- A simple last layer on frozen BioCLIP fingerprints: 42.6 % on 8 places; averaged with DINOv2 47.2 % (worse).
- Answering only when sure enough (threshold chosen on the other places): about 79 % right, but only on 28 % of photos.
- The right answer is among the 3 guesses the app shows: 77.4 % (8 places, installed model).
- Still to run when continued: 336 px + 4 frozen blocks on the 3 places (queue lines `both_*`), then the best setting
  on all 8 places before any install. Gains so far are 1–3 points, far from 80 %.
