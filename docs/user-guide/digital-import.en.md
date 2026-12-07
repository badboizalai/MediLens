# Digital import: PDF, Word and FHIR files (EN)

> Draft for review by the Clinical Safety Officer and the regulatory owner. Not yet published to users. Screenshots are placeholders. Terms follow the VI–EN glossary (`docs/brd/glossary-vi-en.md`). See also the [user guide](user-guide.en.md) and the [FAQ](faq.en.md).

Some records already exist as digital files: a PDF from a hospital portal, a Word document or a FHIR file exported by a system. You can add these files in MediLens instead of photographing them. MediLens reads the text in the file, then you check the result before it counts.

**Illustration, not a substitute for your doctor.** <!-- claims-ok -->

## 1. Which files you can add
| File | What MediLens reads | Notes |
|---|---|---|
| **PDF with a text layer** | The text stored in the PDF | Text is read directly, so the page is not read as a picture. |
| **Scanned PDF** (a picture of a page, no text) | The page image, as for a photo | Read the same way as a photo. |
| **Word document (.docx)** | The text of the document body | Pictures and embedded objects inside the file are not read. |
| **FHIR R4 JSON bundle (.json)** | Condition, Observation and Procedure entries | Other JSON files are rejected. |
| JPG, PNG, HEIC photos | The image | See [capture guide](capture-guide.en.md). |

## 2. Limits
- **20 MB** per file, for every type.
- **FHIR JSON: 5 MB** per file, with at most 1,000 entries.
- **Word: 50 MB** of content after unpacking.
- **Up to 50 pages** in one PDF.
- **Up to 30 files** per upload. Each file is one document. To add more, add each one.

## 3. What is not accepted
- Word files with **macros** (for example `.docm`), embedded objects, or links to outside files. Save a copy without macros and without linked content, then add it again.
- PDFs that are **password-protected or encrypted**, or that contain **scripts, launch actions or embedded files**. Save an unprotected copy, or add photos of the pages.
- PDFs that use **object streams** (compressed internal structure). MediLens cannot check these safely, so they are rejected (reason code `pdf_uninspectable`). Take photos or a scan of the pages and add those instead.
- PDFs with extra data appended after the end of the file, or files that are not really the type their name says.
- FHIR files that are not an R4 **Bundle**.

A rejected file is not read, and no record is created from it. The upload shows as rejected.

## 4. What happens after import
1. **Reading.** You see each step, as for a photo.
2. **Check your record.** The values MediLens found appear on **Check your record**. Each field shows where it came from: *AI extracted*, *You edited* or *Confirmed*. Fields MediLens is not sure about are marked *Needs check*.
3. **Compare with the original.** Use **Show on page** to see where a value was found, and compare it with your original file.
4. **Confirm.** Only confirmed information appears on your body map and can be shared.

Only a FHIR file whose codes are all heart (cardiology) codes is mapped directly from its codes. Other FHIR files, including dental and cancer (oncology) files, are read as text, the same way as a PDF or Word document. Either way, the imported data still needs your review.

## 5. Privacy
- A digital file is health data. Only you can see it unless you share.
- Before you upload, remove other people's names and identity numbers from the file if you do not need them.
- Donating copies is a separate, optional choice in **Settings > Privacy**. Nothing is ticked for you.

## 6. What MediLens does NOT do
- It does not tell you what condition you have, and does not diagnose from a file. <!-- claims-ok -->
- It does not suggest medicines, amounts of medicine, or whether to stop or change a medicine.
- It does not predict how an illness will progress or how long anything will last.
- It does not check whether the file is correct or complete. The file may contain wrong or outdated content, so compare it with your original record.
- It does not read pictures inside a Word file, or FHIR resource types other than Condition, Observation and Procedure.
- **In an emergency (for example severe chest pain, trouble breathing, heavy bleeding), call 115 or go to the nearest emergency department. Do not use this app.**

---
Back to: [user guide (EN)](user-guide.en.md) · [capture guide (EN)](capture-guide.en.md) · [FAQ (EN)](faq.en.md)
