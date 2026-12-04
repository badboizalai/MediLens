# CT scan viewer (illustration): how to use it (EN)

> Draft for review by the Clinical Safety Officer and the regulatory owner. Not yet published to users. This feature is in beta and behind a feature flag. Screenshots are placeholders. Terms follow the VI–EN glossary (`docs/brd/glossary-vi-en.md`). See also the [user guide](user-guide.en.md) and the [digital import guide](digital-import.en.md).

The CT viewer lets you look through the slices of your own CT scan and see a **3D illustration** built from it. It is there to help you understand your records alongside your doctor's explanation.

**Illustration only. It is not a radiology read, and it does not diagnose.** Your doctor reads your scan. <!-- claims-ok -->

## 1. What the CT viewer is, and is not
| It is | It is not |
|---|---|
| A way to scroll through the slices of your scan, as they were saved | A reading of your scan by MediLens or by AI |
| A 3D illustration of your organs, shaped from your scan | A measurement tool: no sizes, volumes or scores are shown |
| A place where findings written in your doctor's report can be shown on the body | A source of new findings. Findings come from your written report only |

- MediLens does **not** detect, outline or measure anything on your scan. <!-- claims-ok -->
- MediLens does **not** tell you what condition you have, how serious it is, or what will happen next. <!-- claims-ok -->
- The 3D model is **not** an exact copy of your body. Its position and shape are approximate.

## 2. Availability
- The CT viewer is in **beta**. It is switched on with a **feature flag**, so you may not see it yet, even if other features are on for you.
- If you do not see the CT option, your account is not enabled. Nothing is wrong with your account.

## 3. Upload a CT series
1. Export your CT images as **one ZIP file**. The ZIP must contain one scan series (the set of slices from one study).
2. The ZIP can be at most **1 GB**. A larger file is rejected, and no record is created.
3. Upload the ZIP. The status shows each step, as for other records.
4. **Identifying data is removed before processing.** Names, birth dates, patient IDs, hospital names and similar details are taken out of the scan file and the image text before any further step. <!-- claims-ok -->
5. If a file is rejected, it is not read. You can upload it again after you fix the problem.

Before you upload, use only a scan that is yours and that you have permission to share. Do not upload scans of other people.

## 4. Slice viewer basics
- **Scroll** through the slices with the mouse wheel, the slider, or the **up and down arrow keys**.
- **Window presets** change the brightness and contrast of the image, so that soft tissue, bone or lungs are easier to see. A preset only changes how the picture looks. It does not mark anything as abnormal.
- **Zoom** in and out to see a part of the slice more closely.
- The label above each slice says **"Illustration"**. Slices are shown as saved; the app does not read them.

## 5. The 3D model built from your scan
- The 3D model is built from the shapes of your organs in the scan. It is shown as an illustration, with the note **"Illustration built from your scan — not a diagnosis"**. <!-- claims-ok -->
- Drag to rotate. Click a coloured region in the list to see its name.
- A part of the model that cannot be matched to a body region is **hidden**, and the screen says how many parts were hidden.
- While the model is loading, or if it is not ready, the screen says so. What you see then is **not** your scan.

## 6. Compare mode (planned)
- Compare mode is planned, not yet available. When it is on, one side shows a **generic template** body, and the other side shows the **3D illustration built from your scan**.
- The two sides are placed approximately. Differences between them are caused by the way the picture is made. They are **not** a measurement, and you should not read them as a change in your body.
- Check the label on each side and the study date before you compare.

## 7. Findings come from your written report
- Where a finding is shown on the body, it comes from the **written report** your doctor wrote, after you have checked it.
- The CT viewer does not add findings from the images. If your report does not mention something, MediLens does not show it.
- Your doctor's report is the source to trust. Ask your doctor what it means.

## 8. Privacy and deletion
- A CT scan is health data. Only you can see it unless you share it.
- Identifying data is removed before processing. The copies kept for the viewer do not include it. <!-- claims-ok -->
- You can **delete** your CT scan at any time in your account. Deleting removes the scan, the slices and the 3D model made from it. Copies in backups are removed on the normal backup schedule.
- Donating copies is a separate, optional choice in **Settings > Privacy**. Nothing is ticked for you.

## 9. If something looks wrong
- If a slice, a model or a label looks wrong, or does not match your report, **do not rely on it**.
- Tell us what you saw through the feedback channel shown in the app, or through your support contact. Do not include your name or personal details in the text.
- **Ask your doctor** about what your scan and report mean. Only your doctor can explain your condition.

## 10. What MediLens does NOT do
- It does not read your CT scan, and does not detect, outline, measure or diagnose anything on it. <!-- claims-ok -->
- It does not show sizes, volumes, density values or changes between scans. <!-- claims-ok -->
- It does not suggest medicines, amounts of medicine, treatments, or whether to stop or change a medicine.
- It does not predict how an illness will progress or how long anything will last.
- It does not replace a radiology report or your doctor's advice. <!-- claims-ok -->
- **In an emergency (for example severe chest pain, trouble breathing, heavy bleeding), call 115 or go to the nearest emergency department. Do not use this app.**

---
Back to: [user guide (EN)](user-guide.en.md) · [digital import (EN)](digital-import.en.md) · [FAQ (EN)](faq.en.md)
