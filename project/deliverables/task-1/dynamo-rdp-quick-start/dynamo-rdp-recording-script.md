# Dynamo Windows RDP recording script

Target: 75-90 seconds. Capture the actual Windows Remote Desktop Connection client.
Status: Ready for capture; no Windows recording has been made.

Prerequisites: assigned VM, authorized Windows account, confirmed username format and MFA behavior. Capture at 1920 x 1080, enlarge the client enough to read, and hide notifications. Pause capture for password entry and MFA. Do not show saved credentials, unrelated desktops, private files, or other users' work.

1. **0:00-0:10 | Open the client.** Show the Windows desktop. Press Windows + R, enter `mstsc`, then press Enter. Narration: "Here's how to access your assigned Dynamo virtual machine directly from Windows using Remote Desktop Connection."
2. **0:10-0:25 | Enter the hostname.** Show the Computer field and enter the assigned hostname. Narration: "Enter the full hostname provided for your assigned VM. This example uses Dynamo zero two. Then select Connect." If the "Do you trust this remote connection?" warning appears, show that Remote computer matches the assigned hostname, leave "Don't ask me again" unticked, and select Connect. Narration: "If Windows asks whether you trust this connection, check that the remote computer is your assigned VM, then select Connect."
3. **0:25-0:40 | Choose the account.** Show only non-sensitive account-selection controls. Narration: "Use the Windows account details supplied by the Dynamo administrator. If Windows selects a different account, choose More choices, then Use a different account." Pause capture before entering credentials; resume after authentication. Add the confirmed MFA instructions before recording this segment.
4. **0:40-0:55 | Verify the destination.** If a certificate prompt occurs, record only after administrator verification. Narration: "Check that the destination matches your assigned VM. If a certificate warning appears, confirm the expected certificate with your administrator before proceeding." Show a clean remote desktop after login.
5. **0:55-1:15 | Disconnect.** Close the RDP window without signing out of an active work session. Narration: "Save your work. Closing the Remote Desktop window disconnects your session and can leave applications running. Sign out only when your work is finished. Do not shut down a shared VM."
6. **1:15-1:25 | Help.** End card: "Check hostname and username format. Send the exact error to your administrator. Never send passwords." Narration: "If access fails, check the hostname and account format, then contact your administrator with the exact error message."

Before release: confirm username format and MFA, perform one successful connection on Windows, review all frames for secrets, check captions against narration, and verify the exported MP4 plays with readable text and clear audio.
