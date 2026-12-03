# MediLens user guide (draft)

> Draft for review by the Clinical Safety Officer and the regulatory owner. Not yet published to users. Screenshots are placeholders. Features marked **Coming soon** are not yet reachable in the app. Terms follow the VI–EN glossary (`docs/brd/glossary-vi-en.md`). See also the [FAQ](faq.en.md) and the [API docs index](../api/README.md) for developers.

MediLens helps you understand your own medical records. Use it alongside your doctor's advice.

**Illustration, not a substitute for your doctor.** <!-- claims-ok -->

## What MediLens does not do
- It does not tell you what condition you have. MediLens works alongside your doctor, not instead of them. <!-- claims-ok -->
- It does not suggest medicines, amounts of medicine, or whether to stop or change a medicine.
- It does not predict how an illness will progress or how long anything will last.
- Colours on the body map only show what is written in your record. They are an illustration.
- **In an emergency (for example severe chest pain, trouble breathing, heavy bleeding), call 115 or go to the nearest emergency department. Do not use this app.**

MediLens does not answer questions about medicine amounts or outlook. It only shows what your record says, in plain language, and points you to your care team for those questions. If you describe emergency signs, it shows the 115 message first.

## 1. Sign in
Open MediLens and choose **Continue to sign in**. After signing in you see **Your records** with an **Add a record** link.
*[Screenshot placeholder: sign-in page with the single "Continue to sign in" button.]*

## 2. Add a record
A record is one **medical document** (glossary: *Tài liệu y tế*): one photo, one PDF, or one multi-page document. Button labels in the app use the word "record".

The first time you add a record, MediLens asks for your consent on the screen **Before you add a record**. Each choice is separate and nothing is ticked for you:
- **Required to add records:** *Process my health records to provide MediLens*, and *AI processing and processing outside Vietnam*. Without these two you cannot upload.
- **Optional:** *Donate de-identified copies to improve models*, and *Product analytics*.

Tick the choices you agree to, then choose **Save my choices and continue**. You can change them later in Settings > Privacy (section 10).

1. Choose **Add a record** (the page is titled "Add a medical record").
2. Choose **Take photo** or **Choose file**, or drop a file on the page. Accepted: JPG, PNG, HEIC or PDF, up to 20 MB per file and 30 pages per document.
3. Check the list of **Selected pages**. You can move a page up or down, or remove it.
4. Choose **Upload**. If the connection drops, choose **Retry**.

If a file is the wrong type, too large, empty, or has too many pages, you see a message saying which file and why. Uploading the same file twice does not create a second record.
*[Screenshot placeholder: upload page with three selected pages and the tips panel.]*

## 3. Take a clear photo (and fix a blurry one)
See the [capture guide](capture-guide.en.md). In short: bright even light, page flat, phone straight above, all four corners in view, no flash on glossy paper, cover other people's names.

While your record is read you see the steps **Waiting to start**, **Reading your record** and **Finding the details**. It takes about 2 minutes and you can leave the page. The app then shows **Check your record** when the draft is ready.

If a photo cannot be read, the screen says **Let's try another photo** with the reason:
- *Blurry*: retake in good light, holding the phone parallel to the page.
- *Too dark*: retake in a brighter place, without flash on glossy paper.
- *Not a document*: put the whole page in view.

Choose **Take a new photo**. This is normal and does not mean you did something wrong. If the file cannot be accepted at all, you see **We couldn't accept this file** and **Upload again**.
*[Screenshot placeholder: "Let's try another photo" screen with the blurry reason.]*

## 4. Check and confirm the fields
When the draft is ready, choose **Check your record**. A **draft** (glossary: *Bản nháp*) is not shown on the body map until you confirm it.
1. Each field shows where it came from: **AI extracted**, **You edited** or **Confirmed**. (AI extraction is the reading of the text by software; it can make mistakes.)
2. Fields marked **Needs check** are ones MediLens is not sure about. You must check these.
3. Choose **Show on page** to see the original page with the spot highlighted. If the preview is not available, the screen says so.
4. Edit the value and choose **Save change**, or choose **Confirm this value**.
5. The counter shows how many items are left. When none are left, choose **Confirm document**. If something still needs checking, the screen lists it and does not confirm.

Only **confirmed** (glossary: *Đã xác nhận*) information appears on the body view and can be shared. Please check every field, because AI can misread.
*[Screenshot placeholder: review screen with one yellow "Needs check" field and the page preview.]*

## 5. Read the body map
Open the body page of your profile. You see the front and back of the body and a list of **Regions with findings**.
- Each region is coloured and also labelled in words: *Monitor*, *Mild*, *Moderate*, *Severe*, *Metastasis / spread*, *Reference*. These are the **severity** levels (glossary: *Mức độ nghiêm trọng*) written in your record. Colour is never the only signal.
- Spread (**metastasis**, glossary: *Di căn*) appears only when your record states it.
- On a device that supports it you can use the **3D view**: drag to rotate, scroll to zoom, click a coloured region, press Escape to reset. Choose **Switch to 2D map** at any time. On slow devices, or with data saving on, MediLens shows the 2D map and tells you why.
- For now the 3D models are simple stand-in shapes, not detailed anatomy.
- Each colour belongs to a **body region** (glossary: *Vùng cơ thể*). Region names come from your record.

### Units (specialty views)
A **Unit** (glossary: *Đơn vị chuyên khoa*) is a view for one specialty. Units only show what is confirmed in your record.
- **Teeth chart (Dental): available.** Open the teeth chart page of your profile. It shows teeth as numbered by FDI (for example tooth 36 is the lower left first molar). Each tooth with a note is listed, and selecting a tooth shows its note. Notes can be *dental caries*, *filling* or *missing tooth*, as written in your record. The chart is an illustration of what your record says, not medical advice.
- **Oncology summary: coming soon.** The summary will show the main site noted in your record first. Details will stay hidden until you choose **Show details**.
- **Cardiology: coming soon.**

*[Screenshot placeholder: 2D body map with the region list. Second placeholder: 3D view with a selected region. Third placeholder: teeth chart with one selected tooth.]*

## 6. Compare two visits
Open the timeline page (**Compare two visits**; glossary: *Dòng thời gian*). Pick a **First visit** and a **Second visit**. You see the body view for each, a list of what is **Listed only in the first visit**, **Listed only in the second visit** or **Listed in both visits**, and measurements side by side. With only one confirmed visit there is nothing to compare yet.

The list only shows what each record mentions. It does not say whether anything is better or worse. Ask your doctor what it means.
*[Screenshot placeholder: timeline with two visits and the differences list.]*

## 7. Notes you described
Your own description of a symptom or finding is called a **patient-reported** note. It is always labelled **you described**. It has no medical code and no severity colour. On the 2D map it appears in a neutral style, and in the list of regions it is marked *(you described)*. If a note cannot be placed on the body, it appears under **Not placed on the body**.

**Adding a note in the app: coming soon.** There is no screen to write a new note yet. If you describe emergency signs, the 115 message comes first.

## 8. Questions about your record
The app has no question-and-answer screen. It shows what your record says, and it does not give a diagnosis, dosing or prognosis (BR-042). For questions about a condition, a medicine or how it will go, ask your doctor. <!-- claims-ok -->

## 9. Share with a clinician, and stop sharing
Open **Share with a clinician** for the profile. This is **time-limited sharing** (glossary: *Chia sẻ có thời hạn*).
1. Enter the recipient's user ID. They must have a MediLens account and give you their ID.
2. Choose how long access lasts: **1 hour**, **1 day**, **3 days** or **7 days** (the maximum). It ends automatically.
3. Choose **Create share**. What is shared: confirmed findings, view only.
4. Under **Your shares** you see each share as *Active*, *Expired* or *Revoked*, with the time left.
5. To stop sooner, choose **Revoke**, then **Yes, revoke**. Access ends right away.

The recipient sees a "view only" banner, cannot edit or download, and sees a watermark with their ID, the share and the end time. After the share ends they see **Access has ended**.
*[Screenshot placeholder: sharing page with one active share. Second placeholder: the clinician view with watermark.]*

## 10. Withdraw consent
Using MediLens for health data needs your **consent** (glossary: *Sự đồng ý*). You can withdraw or agree again at any time in **Settings > Privacy**, under **Your choices**. Each consent shows **Agreed** or **Not agreed**. Choose **Withdraw** to withdraw it, or **Agree again** to give it again.

When you withdraw, the app shows what happens:
- *Process my health records to provide MediLens*: new uploads stop. Your existing data is kept until you delete it. You can still download it.
- *AI processing and processing outside Vietnam*: MediLens stops sending your data to AI, so new uploads stop until you agree again.
- *Donate de-identified copies to improve models*: your data is not used in dataset versions created after that.
- *Product analytics*: no new metrics are collected.

## 11. Download or delete your data
Both actions are in **Settings > Privacy**.
- **Download my data:** choose **Download my data** to get a copy of the data MediLens holds about you, as a file.
- **Delete my account:** this **cannot be undone**. Your account and the data linked to it are deleted now. To confirm, type `DELETE MY ACCOUNT` in capitals in the box labelled **Type DELETE MY ACCOUNT to confirm**, then choose **Delete my account**. The button stays disabled until the phrase matches exactly. After deletion you are signed out. Keep your own copy of any document you need before you delete.

## 12. Privacy
- Your records are health data. Only you can see them, unless you share.
- Photograph in a private place and cover other people's details.
- Upload only records you are allowed to share.
- Shares are view-only, time-limited and can be revoked.
- Personal details are removed before text is sent to AI services.

## Quick help
| Problem | What to do |
| --- | --- |
| "Let's try another photo" | Follow the tip shown and retake |
| Upload stops | Choose **Retry** |
| Cannot confirm the document | Check the items listed as still needing your check |
| Shared record says access ended | Ask the owner for a new share |
| Want to download or delete your data | Go to Settings > Privacy (see section 11) |
| Something in the record looks wrong | Check the original page, correct the field, and contact your care team (see the [FAQ](faq.en.md)) |
