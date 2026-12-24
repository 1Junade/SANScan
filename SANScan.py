import sys # python info, used for the windows check and admin relaunch
# check if user is running the program on Windows, if not exit safely
if sys.platform != "win32":
    print("\n SANScan only runs on Windows, exiting.")
    print(" Bye.")
    sys.exit(1) # exit the program with an error

import winreg # read windows registry
import textwrap # text wrap long text to fit terminal
import shutil # get terminal width for textwrap
import ctypes # call windows functions, calling admin
import csv # csv format conversion
import socket # get the computer name
import getpass # get the logged in username
import hashlib # make a SHA-256 fingerprint of the csv export
import os # get the full path of the csv file
from datetime import datetime, timedelta, timezone # turn registry time into a real date

def PrintHeader(title):
    """Prints a header box with the title inside.
    Hands back nothing, it just prints."""
    
    print(f"\n{'=' * 40}")
    print(f" {title}")
    print(f"{'=' * 40}")

def PrintFooter(count):
    """Prints a line and how many entries were found.
    Hands back nothing, it just prints."""
    
    print(f"{'-' * 40}")
    # say entry for 1, entries for anything else
    if count == 1:
        print(f" {count} entry found")
    else:
        print(f" {count} entries found")

def PrintMessage(message):
    """Prints a short message under a header, like not found or empty.
    Hands back nothing, it just prints."""
    
    print(f" {message}")
    print(f"{'-' * 40}")
    
def ExportCSV(rows):
    """Saves rows to a CSV file named with the date and time, so every export gets its own file.
    Starts with Host, User, and Run Time, then each row is a list: Artifact, Key, Name, Value, Last Written.
    Hands back fileName so main can tell the user where it saved."""
    
    fileName = f"SANScan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"  # date and time so every export gets its own file
    with open(fileName, "w", newline="", encoding="utf-8") as file: # open and write as csv
        writer = csv.writer(file)
        writer.writerow(["Host", socket.gethostname()]) # the PC name, like DESKTOP-2U4UIMO
        writer.writerow(["User", getpass.getuser()]) # the Windows users username
        writer.writerow(["Run Time", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")]) # right now in UTC, same format as KeyTime
        writer.writerow([]) # blank row between run info and data
        writer.writerow(["Artifact", "Key", "Name", "Value", "Last Written"]) # csv headers
        for row in rows: # write each row to the csv
            safeRow = [] # new copy of the row that is safe to open in excel
            for item in row: # check each box in the row
                if str(item).startswith(("=", "+", "-", "@", "\t", "\r")): # excel could run these as a formula
                    safeRow.append("'" + item)
                else:
                    safeRow.append(item)
            writer.writerow(safeRow)   
    return fileName

def HashFile(fileName):
    """Makes a SHA-256 hash of a file so you can prove later it was not changed.
    Hands back the hash as a 64 character string."""

    with open(fileName, "rb") as file: # rb means read the raw bytes
        return hashlib.sha256(file.read()).hexdigest()

def ShowMenu():
    """Prints the menu so the user can pick an artifact to run.
    Hands back nothing, it just prints."""
    PrintHeader("SANScan Menu")
    print("  1. Run MRU")
    print("  2. Typed Paths")
    print("  3. Run Keys")
    print("  4. Saved Networks")
    print("  5. Export to CSV")
    print("  0. Quit")
    print(f"{'-' * 40}")

def GetValue(netFolder, valueName):
    """Grabs one value from a network folder by its name.
    Hands back the data, or None if the value is missing."""
    
    try: 
        data, valType = winreg.QueryValueEx(netFolder, valueName)
        return data  # hand back just the data
    except OSError:  # catch if the value is missing, like ProfileName
        return None # value is missing or could not be read

def KeyTime(folder):
    """Turns a key's last written time into a readable UTC date.
    Hands back the date as a string."""

    rawTime = winreg.QueryInfoKey(folder)[2] # 100 nanosecond ticks since Jan 1 1601
    if rawTime == 0:  # check if rawTime is equal to 0 to catch tampering or errors
        return "Unknown"
    realTime = datetime(1601, 1, 1, tzinfo=timezone.utc) + timedelta(microseconds=rawTime // 10) # convert to microseconds and add to Jan 1 1601
    return realTime.strftime("%Y-%m-%d %H:%M:%S UTC")
    
def RunMRU():
    """Reads RunMRU from the registry, the commands typed in the Run box.
    Hands back MRUdict (letter to command), MRUorder (newest first), and KTime (when the key was last written).
    Hands back None, "", and None if RunMRU does not exist.
    Hands back "denied", "", and None if RunMRU is locked."""
    
    # check if RunMRU exists
    try:
        folder = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\RunMRU") 
    except FileNotFoundError:
        return None, "", None
    except PermissionError: # key is there but key is locked, so windows blocks the scan
        return "denied", "", None
    MRUdict = {}
    MRUorder = "" # backup incase MRUList doesnt exist

    with folder: # open folder
        KTime = KeyTime(folder) # get the last written time of the folder
        numValue = winreg.QueryInfoKey(folder)[1] # grab the amount of papers in the folder
        for i in range(numValue): # loop through numValue (number of papers in the folder)
            # grab paper number(i) from folder, typed = what was typed, valType = (1,2,etc)
            letter, typed, valType = winreg.EnumValue(folder, i)
            if not isinstance(typed, str): # check if typed is a str, and keep it with a label so nothing gets hidden
                MRUdict[letter] = f"Not text: {typed}"
                continue
            if letter == "MRUList":
                MRUorder = typed # get data, the order of MRUList
            else:
                if typed.endswith(r"\1"):
                    MRUdict[letter] = typed[:-2] # slice last two chars \1 only if its there
                else:
                    MRUdict[letter] = typed # no \1 is saved normally 
    return MRUdict, MRUorder, KTime # hand back MRUdict, MRUorder, and KTime
            
def RunTypedPaths():
    """Reads TypedPaths from the registry, the paths typed in the File Explorer address bar.
    Hands back TypedPath_dict (url name to path) and KTime (when the key was last written).
    Hands back None and None if TypedPaths does not exist.
    Hands back "denied" and None if TypedPaths is locked."""

    # check if TypedPaths exist
    try:
        folder = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\TypedPaths")
    except FileNotFoundError:
        return None, None  # return None, incase TypedPaths doesnt exist
    except PermissionError:
        return "denied", None  # return denied, incase TypedPaths is locked
    TypedPath_dict = {} 

    with folder: # open folder and automatically close when done
        KTime = KeyTime(folder) # get the last written time of the folder
        numValue = winreg.QueryInfoKey(folder)[1] # grab the amount of papers inside the TypedPaths folder
        for i in range(numValue): # loop through each paper inside the folder
            # grab paper number(i), Name = url1, url2, etc, Path = what was typed in the address bar
            Name, Path, valType = winreg.EnumValue(folder, i)
            if not isinstance(Path, str): #Check if Path is a string
                TypedPath_dict[Name] = f"Not text: {Path}" # add name and path to dict with a label so nothing gets hidden
                continue
            TypedPath_dict[Name] = Path # add name and path to dict
    return TypedPath_dict, KTime # hand back new TypedPath_dict and KTime

def RunKeys(hive, path):
    """Reads one Run or RunOnce key from the registry, the programs that start when a user logs in.
    hive and path come from main, so one function can read any of the 6 keys.
    Hands back RunPath_dict (app name to full path) and KTime (when the key was last written).
    Hands back None and None if the key does not exist.
    Hands back "denied" and None if the key is locked."""

    # check if the key exists
    try:
        folder = winreg.OpenKey(hive, path) # open whichever key main handed in
    except FileNotFoundError: # return None and leave function if the key does not exist
        return None, None
    except PermissionError: # key is there but windows is blocking the scan
        return "denied", None
    RunPath_dict = {}
    with folder: # open folder and automatically close when done
        KTime = KeyTime(folder) # get the last written time of the folder
        numValue = winreg.QueryInfoKey(folder)[1] # grab the amount of papers inside the RunKeys folder
        for i in range(numValue): # loop through the RunKeys folder
            # grabs Paper num from folder, Name = Spotify, Discord, Mozilla, etc, Path, full path of startup apps
            Name, fullPath, valType = winreg.EnumValue(folder, i)
            if not isinstance(fullPath, str): #Check if fullPath is a string
                RunPath_dict[Name] = f"Not text: {fullPath}" # add name and path to dict with a label so nothing gets hidden
                continue
            RunPath_dict[Name] = fullPath # Adds fullPath to the dict with the key Name
    return RunPath_dict, KTime  # hand back new dict RunPath_dict and KTime

def RunWifi():
    """Reads the network profiles Windows saved for every network the PC joined.
    Needs admin since it reads HKEY_LOCAL_MACHINE, main checks for admin first.
    Hands back wifiList, a list of dicts with each network's Name.
    Hands back None if the network folder does not exist, or an empty list if no networks are saved.
    Hands back "denied" if the network folder is locked and cannot be read."""
    # check if Network list profiles exist
    try:
        folder = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\NetworkList\Profiles")
    except FileNotFoundError:
        return None # return None if the network folder doesnt exist
    except PermissionError:
        return "denied" # return denied if the network folder is locked
    
    wifiList = []
    with folder: # closes folder by itself when block ends
        numFolders = winreg.QueryInfoKey(folder)[0] # how many network folders are inside
        for i in range(numFolders): # loop through the amount of folders
            networkGUID = winreg.EnumKey(folder, i) # name of the network folder number i
            try:
                with winreg.OpenKey(folder, networkGUID) as netFolder: # open just the current network folder
                    netName = GetValue(netFolder, "ProfileName")
            except OSError:
                netName = "Can't Read" # this network failed, keep going with the rest
            if not netName: # check if a network profile name is missing
                netName = "No Name Found."
            netInfo = {} # new dict for this network
            netInfo["Name"] = netName # save the name of the network
            wifiList.append(netInfo) # add network to the list       
    return wifiList

def main():
    """Starts SANScan. Asks for admin with a popup, then runs the menu loop until the user quits."""

    if not ctypes.windll.shell32.IsUserAnAdmin():

        # check if user is running as admin, if not relaunch with admin popup, result > 32 means user ran as admin
        result = ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{__file__}"', None, 1)
        if result > 32:
            sys.exit() # close the non admin copy
        else: 
            print("SANScan isn't running as admin and Saved Networks scan will not work.")
    # each key, which hive, and the path inside it
    # programs are set up in 6 different spots, so now it checks all 6 places programs live
    RunKeyList = [
        # run starts a program every time a user logs in just for your account
        ("HKCU Run", winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"),
        # run starts a program for every user who logs in, every account
        ("HKLM Run", winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
        # runs a program one time at your next login, then deletes itself, just for your account
        ("HKCU RunOnce", winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\RunOnce"),
        # runs a program one time at the next login for every user, then deletes itself
        ("HKLM RunOnce", winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce"),
        # same as HKLM Run, but where 32 bit programs set themselves to start for every user
        ("HKLM Run (32 bit)", winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"),
        # same as HKLM RunOnce, but for 32 bit programs, runs once then deletes itself
        ("HKLM RunOnce (32 bit)", winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\RunOnce"),
    ]
        
    while True:
        
        ShowMenu() # show menu on each loop
        try:

            # take user input from the menu
            UserInput = int (input("\nEnter a menu number: "))
        except ValueError:
            print(" Enter a valid menu number.")
            continue
        except (KeyboardInterrupt, EOFError): # Ctrl+C quits program without an error, and so does Ctrl+Z
            break

        if UserInput == 0:
            # user quits and leaves program
            print("\n Quitting SANScan...")
            print(" Bye.")
            break

        elif UserInput == 1:
            MRUdict, MRUorder, KTime = RunMRU()
            PrintHeader("RunMRU")
            if KTime is not None: # if key time is not none, happens when RunMRU does exist
                print(f" Last written: {KTime}")
            # check if MRUdict is empty or not found
            if MRUdict is None:
                PrintMessage("RunMRU does not exist.")
            elif MRUdict == {}:
                PrintMessage("RunMRU exists but is empty, possibly been cleared, or has not been used.")
            # check if key is locked
            elif MRUdict == "denied":
                PrintMessage("RunMRU exists but access was denied.")
            else:
                if MRUorder == "": # check if MRUList exists
                    print(" MRUList is missing so the real order is Unknown.")
                    for num, nextLetter in enumerate(MRUdict, start=1): # Loop through the MRUdict it whatever order the registry handed it
                        print(f"  {num}. [{nextLetter}] {MRUdict[nextLetter]}")
                else: # loop normally if MRUList exists
                    print(" Newest first.")
                    # loops for each letter in the MRUorder, newest first, num counts the list
                    for num, nextLetter in enumerate(MRUorder, start=1):
                        # checks whether a letter is really in the dict, or been deleted / missing
                        if nextLetter in MRUdict:
                            print(f"  {num}. [{nextLetter}] {MRUdict[nextLetter]}")
                        else:
                            print(f"  {num}. [{nextLetter}] missing, possibly deleted.")
                    for letter in MRUdict: # loop through the MRUdict to find any letters not in MRUList
                        if letter not in MRUorder: 
                            print(f"  [{letter}] {MRUdict[letter]} not in MRUList, order unknown.")
                PrintFooter(len(MRUdict))

        elif UserInput == 2:
            # catch RunTypedPaths
            TypedPaths_dict, KTime = RunTypedPaths()
            PrintHeader("Typed Paths (newest first)")
            if KTime is not None: # if key time is not none, happens when TypedPaths does exist
                print(f" Last written: {KTime}")
            if TypedPaths_dict is None: # catch if TypedPaths doesnt exist at all
                PrintMessage("TypedPaths does not exist.")
            elif TypedPaths_dict == {}: # check if TypedPaths_dict exists but is empty
                PrintMessage("TypedPaths exists but is empty, possibly been cleared or has not been used.")
            elif TypedPaths_dict == "denied": # check whether TypedPaths is locked
                PrintMessage("TypedPaths exists but access was denied.")
            else:
                shown = [] # remember which urls got printed, so odd names can still be found
                highest = 0  # biggest url number so far, so missing ones still get flagged
                for name in TypedPaths_dict:
                    if name.startswith("url") and name[3:].isdecimal() and len(name) <= 5: # only url1 to url99, skips trash so int doesnt crash
                        urlNum = int(name[3:])
                        if urlNum > highest:
                            highest = urlNum
                for num in range(1, highest + 1):  # count url1 url2, etc in order, newest first
                    urlName = f"url{num}"
                    # checks whether a url is in the dict, or has been deleted / missing
                    if urlName in TypedPaths_dict:
                        print(f"  {num}. {TypedPaths_dict[urlName]}")
                        shown.append(urlName) # remember this one got printed
                    else:
                        print(f"  {num}. missing, possibly deleted")
                for name in TypedPaths_dict: # loop through the dict to find any urls not in the url1, url2, etc order
                    if name not in shown:
                        print(f"  [{name}] {TypedPaths_dict[name]} not a normal url name.")
                PrintFooter(len(TypedPaths_dict))

        elif UserInput == 3:
            for label, hive, path in RunKeyList: # loop through each key
                # catch Runkeys_Path_dict from RunKeys()
                Runkeys_Path_dict, KTime = RunKeys(hive, path)
                PrintHeader(label)
                if KTime is not None: # if key time is not none, happens when RunKeys does exist
                    print(f" Last written: {KTime}")
                if Runkeys_Path_dict is None: # check if Runkeys exists
                    PrintMessage(f"{label} does not exist.")
                elif Runkeys_Path_dict == {}: # check whether Runkeys path exists but is empty
                    PrintMessage(f"{label} exists but is empty, possibly has no start up applications.")
                elif Runkeys_Path_dict == "denied": # check whether Runkeys is locked
                    PrintMessage(f"{label} exists but access was denied.")
                else:
                    width = shutil.get_terminal_size().columns # get how wide the terminal is
                    # loop through each startup app and its path
                    for appName in Runkeys_Path_dict:
                        print(f"  {appName}") # print app name
                        # print app path under its name, wrapped and indented to fit the terminal
                        print(textwrap.fill(Runkeys_Path_dict[appName], width=width, initial_indent="    ", subsequent_indent="    "))
                    PrintFooter(len(Runkeys_Path_dict))

        elif UserInput == 4:
            PrintHeader("Saved Networks")
            # check if user is running SANScan as Admin
            if not ctypes.windll.shell32.IsUserAnAdmin():
                PrintMessage("Run Program as Admin.")
                continue
            # catch RunWifi list
            RunWifi_list = RunWifi()
            if RunWifi_list is None: # check if network profile exists, if not its possibly been deleted, or never connected to a network
                PrintMessage("Network profiles do not exist.")
            elif RunWifi_list == []: # check if user has any networks in the list
                PrintMessage("Network folder exists, but it is empty, network profiles possibly have been deleted, or no network was ever joined.")
            elif RunWifi_list == "denied": # check whether network profiles are locked
                PrintMessage("Network profiles exist but access was denied.")
            else:
                # loop through each network dict, num counts the list
                for num, network in enumerate(RunWifi_list, start=1):
                    print(f"  {num}. {network['Name']}") # open this networks Name box and print
                PrintFooter(len(RunWifi_list))
                
        elif UserInput == 5:
            # csv export option
            rows = []
            # check, loop, and append RunMRU row
            MRUdict, MRUorder, KTime = RunMRU()
            if MRUdict == "denied": # key is locked, save a row so the export shows it
                rows.append(["RunMRU", "HKCU RunMRU", "", "Access denied", ""])
            elif MRUdict: # true only if it exists and is not empty
                for letter in MRUdict: # loop through dict and append each row
                    rows.append(["RunMRU", "HKCU RunMRU", letter, MRUdict[letter], KTime])
            # check, loop, and append TypedPaths row       
            TypedPaths_dict, KTime = RunTypedPaths()
            if TypedPaths_dict == "denied": # key is locked, save a row so the export shows it
                rows.append(["TypedPaths", "HKCU TypedPaths", "", "Access denied", ""])
            elif TypedPaths_dict: # true only if it exists and is not empty
                for name, path in TypedPaths_dict.items(): # loop through dict and append each row
                    rows.append(["TypedPaths", "HKCU TypedPaths", name, path, KTime])
            # check, loop, and append Run Keys rows
            for label, hive, path in RunKeyList: # loop through each key
                # catch Runkeys_Path_dict from RunKeys()
                Runkeys_Path_dict, KTime = RunKeys(hive, path)
                if Runkeys_Path_dict == "denied": # key is locked, save a row so the export shows it
                    rows.append(["Run Key", label, "", "Access denied", ""])
                elif Runkeys_Path_dict: # true only if it exists and is not empty
                    for appName, fullPath in Runkeys_Path_dict.items():
                        rows.append(["Run Key", label, appName, fullPath, KTime])
            # check if user is running Admin before exporting
            if ctypes.windll.shell32.IsUserAnAdmin():
                # catch RunWifi
                RunWifi_list = RunWifi()
                # check, loop, and append saved networks rows
                if RunWifi_list == "denied": # key is locked, save a row so the export shows it
                    rows.append(["Saved Networks", "HKLM NetworkList Profiles", "", "Access denied", ""])
                elif RunWifi_list: # true only if it exists and is not empty
                    for network in RunWifi_list:
                        rows.append(["Saved Networks", "HKLM NetworkList Profiles", network["Name"], "", ""])
            else: # tell user saved networks was skipped if they arent running as Admin
                print(" Not running as admin, Saved Networks skipped.")
            fileName = ExportCSV(rows) # export csv and catch it
            print(f" Saved {len(rows)} rows to {os.path.abspath(fileName)}")
            fileHashValue = HashFile(fileName) # SHA-256 hash the file to prove integrity
            print(f" SHA-256: {fileHashValue}") # print hash

        else:
            # user enters invalid number value
            print(" Number must be 0-5")

# run the program
if __name__ == "__main__":
    main()