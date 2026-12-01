from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

from pathlib import Path

path = str(Path(__file__).with_name('dynamo-windows-rdp-quick-start.pdf'))  # pip install reportlab
c = canvas.Canvas(path, pagesize=(612,792))
c.setTitle('Dynamo VMs | Windows RDP quick start')
c.setFillColor(HexColor('#123047')); c.rect(0,662,612,130,fill=1,stroke=0)
c.setFillColor(HexColor('#66D5CB')); c.setFont('Helvetica-Bold',10)
c.drawString(42,751,'DYNAMO  /  QUICK START')
c.setFillColorRGB(1,1,1); c.setFont('Helvetica-Bold',25)
c.drawString(42,713,'Connect from Windows')
c.setFont('Helvetica',12); c.drawString(42,686,'Direct access using Remote Desktop Connection (RDP)')
y=638
def block(title, body):
    global y
    c.setFillColor(HexColor('#123047')); c.setFont('Helvetica-Bold',12)
    c.drawString(42,y,title); y-=19
    c.setFillColor(HexColor('#263746')); c.setFont('Helvetica',10.5)
    for line in simpleSplit(body,'Helvetica',10.5,524):
        c.drawString(42,y,line); y-=15
    y-=15
block('Before you begin', 'Have your assigned VM hostname and Windows login details ready. Your username is your account name followed by @production.tacc.utexas.edu, for example yourname@production.tacc.utexas.edu. This guide uses direct RDP; no VPN, gateway, or SSH tunnel step is included.')
block('1  Open Remote Desktop Connection', 'On your Windows computer, press Windows + R, type mstsc, and press Enter.')
block('2  Enter your assigned VM', 'In Computer, enter the full hostname, then select Connect. Example: dynamo03.tacc.utexas.edu. Use the VM assigned to you.')
block('3  Sign in', 'In the username field, enter your account name followed by @production.tacc.utexas.edu (for example yourname@production.tacc.utexas.edu), then your password. The @production.tacc.utexas.edu suffix is required; a bare username is rejected. If Windows shows the wrong account, select More choices, then Use a different account. Complete the two-factor prompt if one appears.')
block('4  Check the destination', 'If a certificate warning appears, check the hostname and confirm the expected certificate with your administrator before continuing. Once connected, verify that you reached the assigned VM.')
block('5  Finish your session', 'Save your work. Closing the RDP window disconnects the session and can leave applications running. Sign out from the remote Start menu only when your work is finished; signing out closes your applications. Do not shut down or restart a shared VM.')
block('Connection trouble?', 'Recheck the assigned hostname and internet connection. For a rejected login, confirm the username ends in @production.tacc.utexas.edu; avoid repeated password guesses. Report the VM hostname and exact error message, without sending your password.')
c.setStrokeColor(HexColor('#CDD8DF')); c.line(42,64,570,64)
c.setFillColor(HexColor('#546674')); c.setFont('Helvetica',8)
c.drawString(42,49,'Verified 4 Nov 2026, username format updated 1 Dec 2026 | Windows Remote Desktop Connection to a Dynamo VM')
c.linkURL('https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/mstsc',(42,30,570,43))
c.drawString(42,34,'Reference: Microsoft Learn - mstsc (Remote Desktop Connection)')
c.save()
