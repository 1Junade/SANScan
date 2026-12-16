import winreg # read windows registry
import textwrap # text wrap long text to fit terminal
import shutil # get terminal width for textwrap
import ctypes # call windows functions, calling admin
import sys # python info used to relaunch as admin

def ShowMenu():
    """Prints the menu so the user can pick an artifact to run.
    Hands back nothing, it just prints."""
    
    print(f"\n{"":-^40}")
    print(f"{"Menu":^40}")
    print(f"{"":-^40}")
    print("1. Run MRU")
    print("2. Run TypedPaths")
    print("3. Run Keys")
    print("4. Run Wifi")
    print("0. Quit")
    print(f"{"":-^40}")

def GetValue(netFolder, valueName):
    """Grabs one value from a network folder by its name.
    Hands back the data, or None if the value is missing."""
    
    try: 
        data, valType = winreg.QueryValueEx(netFolder, valueName)
        return data  # hand back just the data
    except FileNotFoundError:
        return None # no file means value doesnt exist in this network folder
    
def RunMRU():
    """Reads RunMRU from the registry, the commands typed in the Run box.
    Hands back MRUdict (letter to command) and MRUorder (newest first).
    Hands back None and "" if RunMRU does not exist."""
    
    # check if RunMRU exists
    try:
        folder = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\RunMRU") 
    except FileNotFoundError:
        return None, ""
    MRUdict = {}
    MRUorder = "" # backup incase MRUList doesnt exist

    with folder: # open folder
        numValue = winreg.QueryInfoKey(folder)[1] # grab the amount of papers in the folder
        for i in range(numValue): # loop through numValue (number of papers in the folder)
            # grab paper number(i) from folder, typed = what was typed, valType = (1,2,etc)
            letter, typed, valType = winreg.EnumValue(folder, i)
            if not isinstance(typed, str): # check if typed is a str, if not skip the bad value
                print(f"Bad value, Skipped: {typed}")
                continue
            if letter == "MRUList":
                MRUorder = typed # get data, the order of MRUList
            else:
                if typed.endswith(r"\1"):
                    MRUdict[letter] = typed[:-2] # slice last two chars \1 only if its there
                else:
                    MRUdict[letter] = typed # no \1 is saved normally 
    return MRUdict, MRUorder # hand back MRUdict and MRUorder
            
def RunTypedPaths():
    """Reads TypedPaths from the registry, the paths typed in the File Explorer address bar.
    Hands back TypedPath_dict (url name to path).
    Hands back None if TypedPaths does not exist."""

    # check if TypedPaths exist
    try:
        folder = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\TypedPaths")
    except FileNotFoundError:
        return None  # return None, incase TypedPaths doesnt exist
    TypedPath_dict = {} 

    with folder: # open folder and automatically close when done
        numValue = winreg.QueryInfoKey(folder)[1] # grab the amount of papers inside the TypedPaths folder
        for i in range(numValue): # loop through each paper inside the folder
            # grab paper number(i), Name = url1, url2, etc, Path = what was typed in the address bar
            Name, Path, valType = winreg.EnumValue(folder, i)
            if not isinstance(Path, str): #Check if Path is a string
                print(f"Not text, skipped: {Path}")
                continue
            TypedPath_dict[Name] = Path # add name and path to dict
    return TypedPath_dict

def RunKeys():
    """Reads the Run key from the registry, the programs that start when the user logs in.
    Hands back RunPath_dict (app name to full path).
    Hands back None if the Run key does not exist."""

    # check if Run exists
    try:
        folder = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run")
    except FileNotFoundError:
        return None # return None and leave function if RunKeys does not exist
    RunPath_dict = {}
    with folder: # open folder and automatically close when done
        numValue = winreg.QueryInfoKey(folder)[1] # grab the amount of papers inside the RunKeys folder
        for i in range(numValue): # loop through the RunKeys folder
            # grabs Paper num from folder, Name = Spotify, Discord, Mozilla, etc, Path, full path of startup apps
            Name, fullPath, valType = winreg.EnumValue(folder, i)
            if not isinstance(fullPath, str): #Check if fullPath is a string
                print(f"Not text, skipped: {fullPath}")
                continue
            RunPath_dict[Name] = fullPath # Adds fullPath to the dict with the key Name
    return RunPath_dict # hand back new dict

def RunWifi():
    """Reads the network profiles Windows saved for every network the PC joined.
    Needs admin since it reads HKEY_LOCAL_MACHINE, main checks for admin first.
    Hands back wifiList, a list of dicts with each network's Name.
    Hands back None if the network profiles key does not exist, or an empty list if no networks are saved."""

    # check if Network list profiles exist
    try:
        folder = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\NetworkList\Profiles")
    except FileNotFoundError:
        return None # return None if the network folder doesnt exist
    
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
            if netName is None: # check if a network profile name is missing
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
            print("SANScan isn't running as admin and Wi-Fi scan won't work.")

    while True:    

        ShowMenu() # Show menu on each loop
        try:

            # take user input from the menu
            UserInput = int (input("\nEnter a menu number: "))
            print()
        except ValueError:
            print(f"{"":-^40}")
            print("Enter a valid menu number.")
            print(f"{"":-^40}")
            continue
        except KeyboardInterrupt: # Ctrl+C quits program without an error
            break 

        if UserInput == 0:
            # user quits and leaves program
            print(f"{"":-^40}")
            print(f"{"Goodbye!"}")
            print(f"{"":-^40}")
            break

        elif UserInput == 1:
            MRUdict, MRUorder = RunMRU() 
            # check if MRUdict is empty or not found
            if MRUdict is None:
                print(f"{"":-^40}")
                print(f"{"RunMRU does not exist.":^40}")
                print(f"{"":-^40}")
            elif MRUdict == {}:
                print(f"{"":-^40}")
                print(f"{"RunMRU exists but is empty, possibly been cleared, or has not been used.":^40}")
                print(f"{"":-^40}")
            else:
                print(f"{"":-^40}")
                print(f"ORDER: {MRUorder:^25}")
                print(f"{"":-^40}")
                # Loops for each letter in the MRUorder, newest first
                for nextLetter in MRUorder:
                    # checks whether a letter is really in the dict, or been deleted / missing
                    if nextLetter in MRUdict:
                        print(f"{MRUdict[nextLetter]:^40}")
                    else:
                        print(f"Letter: {nextLetter} is Missing")
                print(f"{"":-^40}")
                print(f"{" Run MRU Done":^40}")
                print(f"{"":-^40}")

        elif UserInput == 2:
            # catch RunTypedPaths
            TypedPaths_dict = RunTypedPaths()
            if TypedPaths_dict is None: # catch if TypedPaths doesnt exist at all
                print(f"{"":-^40}")
                print(f"{"TypedPaths does not exist.":^40}")
                print(f"{"":-^40}")
            elif TypedPaths_dict == {}: # check if TypedPaths_dict exists but is empty
                print(f"{"":-^40}")
                print(f"{"TypedPaths exists but is empty, possibly been cleared or has not been used.":^40}")
                print(f"{"":-^40}")
            else:
                print(f"{"":-^40}")
                highest = 0  # biggest url number so far, so missing ones still get flagged
                for name in TypedPaths_dict:
                    if name.startswith("url") and name[3:].isdigit(): # only url + number names, skips trash so int doesnt crash
                        urlNum = int(name[3:])
                        if urlNum > highest:
                            highest = urlNum
                for num in range(1, highest + 1):  # count url1 url2, etc in order, newest first
                    urlName = f"url{num}"
                    # checks whether a url is in the dict, or has been deleted / missing
                    if urlName in TypedPaths_dict:
                        print(f"{TypedPaths_dict[urlName]:^40}")
                    else:
                        print(f"{urlName} is missing.")
                print(f"{"":-^40}")
                print(f"{"TypedPaths Done":^40}")
                print(f"{"":-^40}")

        elif UserInput == 3:
            # catch Runkeys_Path_dict from RunKeys()
            Runkeys_Path_dict = RunKeys()
            if Runkeys_Path_dict is None: # check if Runkeys exists
                print(f"{"":-^40}")
                print(f"{"Run keys does not exist.":^40}")
                print(f"{"":-^40}")
            elif Runkeys_Path_dict == {}: # check whether Runkeys path exists but is empty
                print(f"{"":-^40}")
                print(f"{"Run keys exists but is empty, possibly has no start up applications.":^40}")
                print(f"{"":-^40}")
            else:
                # loop through each startup app and its path
                for appName in Runkeys_Path_dict:
                    print(f"{"":-^40}")
                    print(f"{appName:^40}") # print app name
                    width = shutil.get_terminal_size().columns # get how wide the terminal is
                    print(textwrap.fill(str(Runkeys_Path_dict[appName]), width=width)) # print app name path
                print(f"{"":-^40}")
                print(f"{"Run Keys Done":^40}")
                print(f"{"":-^40}")

        elif UserInput == 4:
            # check if user is running SANScan as Admin
            if not ctypes.windll.shell32.IsUserAnAdmin():
                print(f"{"":-^40}")
                print(f"{"Run Program as Admin.":^40}")
                print(f"{"":-^40}")
                continue    
            # catch RunWifi list           
            RunWifi_list = RunWifi()
            if RunWifi_list is None: # check if network profile exists, if not its possibly been deleted, or never connected to a network
                print(f"{"":-^40}")
                print(f"{"Network profiles do not exist.":^40}")
            elif RunWifi_list == []: # check if user has any networks in the list
                print(f"{"":-^40}")
                print(f"{"Network folder exists, but it is empty, network profiles possibly have been deleted, or no network was ever joined.":^40}")
            else:
                for network in RunWifi_list: # loop through each network dict, one at a time
                    print(f"{"":-^40}")
                    print(network["Name"]) # open this networks Name box and print it
            print(f"{"":-^40}")
        else:
            # user enters invalid number value
            print(f"{"":-^40}")
            print("Number must be 0-4")
            print(f"{"":-^40}")

# run the program
if __name__ == "__main__":
    main()