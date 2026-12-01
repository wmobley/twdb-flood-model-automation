# Secrets review, 2026-11-04

Reviewed: `dynamo-windows-rdp-quick-start.mp4` (final cut, 20.8 s, 1920x1200, no audio track), the first cut and raw `remoteDesktop.mov` (34.7 s) under `source/`, `dynamo-windows-rdp-quick-start.pdf`, `build_quick_start_pdf.py`, and `dynamo-rdp-recording-script.md`. Method: every frame at 2 per second (42 frames) plus the raw recording at 1 per second (35 frames), OCR on each frame, visual check of contact sheets and full-resolution crops.

**Result: not cleared for release.** Four items must be fixed; three are advisory.

## Must fix

| # | Where | What is exposed | Fix |
|---|---|---|---|
| 1 | Final cut 3.5 s to 7 s (Remote Desktop Connection dialog), 9 s to 13.5 s (Windows Security dialog), 14 s to 17 s (login screen); first cut same; raw throughout; PDF step 3; `build_quick_start_pdf.py` line 28 | The shared automation account name `PRODUCTION\dynamo`, also as `dynamo@PRODUCTION.TACC.UTEXAS.EDU`. This is the account every VM shares and that locks after a few failed logins; publishing its name invites exactly those attempts. The caption says `production\<your id>` but the footage shows the real account, and the PDF states it in text. | Re-record signed in as an individual account, or blur the user name field in all three dialogs for the whole time it is on screen. Remove the sentence from the PDF and the build script. |
| 2 | Final cut 12.5 s to 13 s; raw 11 s to 12 s | The password field after typing: twelve masked characters, which gives the password length. The login screen at 14 s to 17 s also shows masked entries in both fields. | Cut from the moment typing starts until the dialog closes, or blur the field. The recording script already calls for pausing capture here. |
| 3 | Final cut 14 s to 17 s (login screen) | The two-factor credential provider shows the banner "Unlicensed version - use is illegal" over the TACC login. Not a secret, but it must not go to TWDB on a UT deliverable, and TACC should know it is showing. | Blur or cut the banner; raise with the DYNAMO administrator. |
| 4 | PDF footer and step 3 | "Windows RDP connection from Dynamo02 to Dynamo03" and "The demonstrated Dynamo03 login uses PRODUCTION\dynamo": the demo was recorded VM to VM, not from a modeler's PC, and it names the shared account. | Rewrite step 3 to the confirmed username format and drop the footer detail. |

## Advisory

| # | Where | Observation | Suggested fix |
|---|---|---|---|
| 5 | Final cut 0 s to 2 s (Start menu) | The recording machine is a Windows Server VM (Server Manager, Azure Arc Setup, Event Viewer visible) with the full installed-software list, recently added apps, and the taskbar search history showing `dynamo03` as a recent connection. | Record from a plain Windows client desktop as the script intends, or trim the Start-menu frames and open `mstsc` from Run. |
| 6 | Final cut, every desktop frame (bottom right) | System tray shows a red badge on a sync icon, muted audio, and one unread notification. The script says to hide notifications. | Clear notifications and turn on Focus Assist before recording. |
| 7 | Raw recording 21 s to 35 s (trimmed from the final cut) | HEC-RAS 7.0.2 opens with an empty project; no paths or data shown. Nothing sensitive, but `source/` must stay out of git and out of the submission package. | Already git-ignored; do not attach `source/` when submitting. |

## Clean

- No certificate warning appears, so no certificate details are shown.
- Hostnames shown are the example `dynamo03.tacc.utexas.edu` only, which the script allows.
- No email addresses, EIDs, IP addresses, file paths, SharePoint content, or other users' windows appear in any frame.
- The video has no audio track, so there is no narration to check against captions; captions match the script's step order.
- PDF metadata carries no author name.
