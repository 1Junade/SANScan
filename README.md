# SANScan

This is a Python script that pulls Windows forensic artifacts from the registry.
Info from the SANS Windows Forensic Analysis poster.

## What it reads

Right now it reads RunMRU, which shows the history of commands typed into the Windows Run Box.
It shows from newest to oldest.

If a letter is in the list but its command is gone, it will flag it as missing, which can mean it was deleted.

If RunMRU exists but is empty the program will let you know. It is possible the user cleared the history or the user has not used the run box yet.

Reads TypedPaths, which is the list of folder paths someone typed in the File Explorer address bar. It also shows the newest first, starting at url1, if a number is skipped it flags as missing.

Run Keys reads the startup programs and their paths. These programs are set to start automatically when you log in. It checks 6 places, HKCU Run, HKLM Run, HKCU RunOnce, HKLM RunOnce, and the 32 bit HKLM Run and RunOnce under WOW6432Node.

HKCU is just your own account, HKLM is every account on the PC. RunOnce runs a program one time, then deletes by itself. WOW6432Node is where 32 bit programs on a 64 bit PC save their keys, so malware can hide there too. This is a persistence spot malware uses, MITRE ATT&CK T1547.001

Saved Networks reads the network profiles Windows saves for every network the PC has joined. Right now it shows each network's name.

Every artifact except Saved Networks shows when its key was last written in UTC format.


## How to run

Open a terminal in the SANScan folder and run the command below:

python SANScan.py

When it starts, a menu will pop up, type the menu number you want to run. Type 0 to quit.

Saved Networks reads the network profiles, which is a part of the registry that needs admin. So, when you start SANScan, it will ask to run as admin with a popup, click Yes, and it will open in a new elevated admin window. If you don't run the scanner with elevated permissions, the program will still run, but Saved Networks scan will not work.

![SANScan running](images/run_keys.png)

| Artifact | Registry path | What it shows |
|---|---|---|
| RunMRU | HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\RunMRU | Commands typed in the Run box |
| TypedPaths | HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\TypedPaths | Folders typed in File Explorer |
| Run Keys | HKCU and HKLM \Software\Microsoft\Windows\CurrentVersion\Run and RunOnce | Programs that start at login |
| Run Keys (32 bit) | HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run and RunOnce | 32 bit programs that start at login |
| Saved Networks | HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\NetworkList\Profiles | Every network the PC joined |

## Export

Option 5 saves everything into a CSV file. The file name has the date and time so each export is its own file. The columns are Artifact, Key, Name, Value, and Last Written. Saved Networks gets skipped if you are not running as admin.

If a value starts with =, +, -, or @, it puts a quote in front so Excel does not run it as a formula.

The CSV starts with the host, user and run time, and SANScan prints a SHA-256 hash of the file after saving the export.

## Forensic notes

The last written time is for the whole key, not each entry, so only the newest entry lines up with it. An empty key with a recent time can mean something was there but then got removed. Something in HKLM Run means whoever put it in there had Admin.

## Requirements

Windows, Python 3 (tested on 3.14).

## Limitations
It reads the live machine you run the script on, it does not read hive files pulled from a disk image yet.

If your PC is 64 bit use 64 bit Python. 32 bit Python reads the WOW6432Node keys instead, so HKLM Run will not be right.

If you click Yes on the admin popup with a different account, HKCU will be that account, not yours.

## Test

To run the test type the command below in SANScan directory in cmd:

python -m unittest -v

## Why

Building my own forensics tool to understand how it works, instead of someone else's tool.
Planning to add more artifacts.