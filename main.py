"""Imports"""

import json
import subprocess
import platform
import sys
import io
from datetime import datetime
from contextlib import redirect_stdout
from pathlib import Path

"""Functions"""

# OS Information
def showOSInfo():
    sysName = platform.uname()

    print("System:", sysName.system)
    print("Node:", sysName.node)
    print("Release:", sysName.release)
    print("Machine:", sysName.machine)
    print("Architecture:", platform.architecture()[0])
    print("Python:", platform.python_version())
    print("Python executable:", sys.executable)


# CPU Information
def showCPUInfo():
    # Powershell Command For Cpu Info
    commandCPU = """
    $cpu = Get-CimInstance Win32_Processor
    @{
        Name = $cpu.Name
        PhysicalCores = $cpu.NumberOfCores
        LogicalCores = $cpu.NumberOfLogicalProcessors
        CurrentMHz = $cpu.CurrentClockSpeed
    } | ConvertTo-Json
    """
    resultCPU = subprocess.run(
        ["powershell", "-Command", commandCPU],
        capture_output=True,
        text=True
    )

    print(resultCPU.stdout.strip())

# RAM Information
def showRAMInfo():
    # Powershell Command For RAM Hardware Info
    commandRAM = """
        Get-CimInstance Win32_PhysicalMemory |
        Select-Object Manufacturer, PartNumber, Capacity, Speed, SMBIOSMemoryType |
        ConvertTo-Json
        """

    resultRAM = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandRAM],
        capture_output=True,
        text=True
    )

    if resultRAM.returncode != 0:
        print("PowerShell Error:")
        print(resultRAM.stderr)
        return

    if not resultRAM.stdout.strip():
        print("PowerShell returned no data.")
        return

    dataRAM = json.loads(resultRAM.stdout)

    # If there is only one RAM stick
    if isinstance(dataRAM, dict):
        dataRAM = [dataRAM]

    for index, ram in enumerate(dataRAM, start=1):
        ramType = {
            20: "DDR",
            21: "DDR2",
            22: "DDR2",
            24: "DDR3",
            26: "DDR4",
            34: "DDR5"
        }.get(ram["SMBIOSMemoryType"], "Unknown")

        print(f"RAM Stick {index}")
        print("Manufacturer:", ram["Manufacturer"].strip())
        print("Capacity:", bytesRead(ram["Capacity"]))
        print("Type:", ramType)
        print("Speed:", ram["Speed"], "MHz")

# RAM Usage
def showRAMUsage():
    # Powershell Command For RAM Info
    commandRAM = """
    $os = Get-CimInstance Win32_OperatingSystem

    [PSCustomObject]@{
        TotalRAM = $os.TotalVisibleMemorySize * 1024
        FreeRAM = $os.FreePhysicalMemory * 1024
        TotalVirtualMemory = $os.TotalVirtualMemorySize * 1024
        FreeVirtualMemory = $os.FreeVirtualMemory * 1024
    } | ConvertTo-Json
    """

    resultRAM = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandRAM],
        capture_output=True,
        text=True
    )

    if resultRAM.returncode != 0:
        print("PowerShell Error:")
        print(resultRAM.stderr)
        return

    if not resultRAM.stdout.strip():
        print("PowerShell returned no data.")
        return

    dataRAM = json.loads(resultRAM.stdout)

    # RAM
    totalRAM = dataRAM["TotalRAM"]
    availableRAM = dataRAM["FreeRAM"]
    usedRAM = totalRAM - availableRAM

    ramPercent = (usedRAM / totalRAM) * 100

    # Virtual Memory
    totalVirtual = dataRAM["TotalVirtualMemory"]
    freeVirtual = dataRAM["FreeVirtualMemory"]
    usedVirtual = totalVirtual - freeVirtual

    virtualPercent = (
        (usedVirtual / totalVirtual) * 100
        if totalVirtual > 0
        else 0
    )

    print("Total RAM:", bytesRead(totalRAM))
    print("Available RAM:", bytesRead(availableRAM))
    print("Used RAM:", bytesRead(usedRAM))
    print("RAM usage:", round(ramPercent, 1), "%")

    print()

    print("Total Virtual Memory:", bytesRead(totalVirtual))
    print("Used Virtual Memory:", bytesRead(usedVirtual))
    print("Virtual Memory usage:", round(virtualPercent, 1), "%")

# Disk Storage Information
def showDiskInfo():
    # Powershell Command For Physical Disk Info
    commandDisk = """
    Get-CimInstance Win32_DiskDrive |
    Select-Object Index, Model, SerialNumber, Size, InterfaceType, MediaType |
    ConvertTo-Json
    """

    resultDisk = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandDisk],
        capture_output=True,
        text=True
    )

    if resultDisk.returncode != 0:
        print("PowerShell Error:")
        print(resultDisk.stderr)
        return

    if not resultDisk.stdout.strip():
        print("PowerShell returned no data.")
        return

    dataDisk = json.loads(resultDisk.stdout)

    if isinstance(dataDisk, dict):
        dataDisk = [dataDisk]

    # Powershell Command For Partition Info
    commandPartition = """
    Get-CimInstance Win32_DiskPartition |
    Select-Object DiskIndex, Name, Index, Size, Type |
    ConvertTo-Json
    """

    resultPartition = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandPartition],
        capture_output=True,
        text=True
    )

    if resultPartition.returncode != 0:
        print("PowerShell Error:")
        print(resultPartition.stderr)
        return

    dataPartition = json.loads(resultPartition.stdout)

    if isinstance(dataPartition, dict):
        dataPartition = [dataPartition]

    # Powershell Command For Logical Disk Info
    commandLogical = """
    Get-CimInstance Win32_LogicalDisk |
    Select-Object DeviceID, VolumeName, FileSystem, Size, FreeSpace |
    ConvertTo-Json
    """

    resultLogical = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandLogical],
        capture_output=True,
        text=True
    )

    if resultLogical.returncode != 0:
        print("PowerShell Error:")
        print(resultLogical.stderr)
        return

    dataLogical = json.loads(resultLogical.stdout)

    if isinstance(dataLogical, dict):
        dataLogical = [dataLogical]

    # Display Disk Information
    for disk in dataDisk:

        diskIndex = disk["Index"]

        print("Disk:", diskIndex)
        print("Name:", disk["Model"])
        print("Type:", disk["MediaType"])
        print("Interface:", disk["InterfaceType"])
        print("Capacity:", bytesRead(disk["Size"]))

        print()
        print("Partitions:")

        for partition in dataPartition:

            if partition["DiskIndex"] != diskIndex:
                continue

            print("  Partition:", partition["Name"])
            print("  Size:", bytesRead(partition["Size"]))
            print("  Type:", partition["Type"])

            # Find the logical drive belonging to this partition
            partitionIndex = partition["Index"]

            commandDrive = f"""
            $partition = Get-CimInstance Win32_DiskPartition |
                Where-Object {{ $_.DiskIndex -eq {diskIndex} -and $_.Index -eq {partitionIndex} }}

            Get-CimAssociatedInstance `
                -InputObject $partition `
                -ResultClassName Win32_LogicalDisk |
                Select-Object DeviceID, VolumeName, FileSystem, Size, FreeSpace |
                ConvertTo-Json
            """

            resultDrive = subprocess.run(
                ["powershell", "-NoProfile", "-Command", commandDrive],
                capture_output=True,
                text=True
            )

            if resultDrive.returncode != 0:
                continue

            if not resultDrive.stdout.strip():
                continue

            drive = json.loads(resultDrive.stdout)

            if isinstance(drive, dict):
                drive = [drive]

            for logical in drive:
                totalSpace = logical["Size"]
                freeSpace = logical["FreeSpace"]
                usedSpace = totalSpace - freeSpace

                percent = (
                    (usedSpace / totalSpace) * 100
                    if totalSpace > 0
                    else 0
                )

                print("    Drive:", logical["DeviceID"])
                print("    Volume:", logical["VolumeName"])
                print("    Filesystem:", logical["FileSystem"])
                print("    Total:", bytesRead(totalSpace))
                print("    Used:", bytesRead(usedSpace))
                print("    Free:", bytesRead(freeSpace))
                print("    Usage:", round(percent, 1), "%")

# Motherboard Information
def showMotherBoardInfo():
    # Powershell Command For Motherboard Info
    commandMotherboard = """
    Get-CimInstance Win32_BaseBoard |
    Select-Object Manufacturer, Product, Version, SerialNumber |
    ConvertTo-Json
    """

    resultMotherboard = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandMotherboard],
        capture_output=True,
        text=True
    )

    if resultMotherboard.returncode != 0:
        print("PowerShell Error:")
        print(resultMotherboard.stderr)
        return

    if not resultMotherboard.stdout.strip():
        print("PowerShell returned no data.")
        return

    dataMotherboard = json.loads(resultMotherboard.stdout)

    print("Manufacturer:", dataMotherboard["Manufacturer"])
    print("Product:", dataMotherboard["Product"])
    print("Version:", dataMotherboard["Version"])

# BIOS Information
def showBIOSInfo():
    # Powershell Command For BIOS Info
    commandBIOS = """
    Get-CimInstance Win32_BIOS |
    Select-Object Manufacturer, Name, Version, SerialNumber, ReleaseDate |
    ConvertTo-Json
    """

    resultBIOS = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandBIOS],
        capture_output=True,
        text=True
    )

    if resultBIOS.returncode != 0:
        print("PowerShell Error:")
        print(resultBIOS.stderr)
        return

    if not resultBIOS.stdout.strip():
        print("PowerShell returned no data.")
        return

    dataBIOS = json.loads(resultBIOS.stdout)

    print("Manufacturer:", dataBIOS["Manufacturer"])
    print("Name:", dataBIOS["Name"])
    print("Version:", dataBIOS["Version"])

    releaseDate = dataBIOS["ReleaseDate"]

    if releaseDate:
        try:
            releaseDate = str(releaseDate)[:8]

            releaseDate = datetime.strptime(
                releaseDate,
                "%Y%m%d"
            ).strftime("%Y-%m-%d")

        except (ValueError, TypeError):
            releaseDate = "Unknown"
    else:
        releaseDate = "Unknown"

    print("Release Date:", releaseDate)

# GPU Information
def showGPUInfo():
    # Powershell Command For GPU Info
    commandGPU = """
    Get-CimInstance Win32_VideoController |
    Select-Object Name, AdapterCompatibility, AdapterRAM,
                  VideoProcessor, DriverVersion, DriverDate,
                  CurrentHorizontalResolution, CurrentVerticalResolution,
                  CurrentRefreshRate, Status |
    ConvertTo-Json
    """

    resultGPU = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandGPU],
        capture_output=True,
        text=True
    )

    if resultGPU.returncode != 0:
        print("PowerShell Error:")
        print(resultGPU.stderr)
        return

    if not resultGPU.stdout.strip():
        print("PowerShell returned no data.")
        return

    dataGPU = json.loads(resultGPU.stdout)

    if isinstance(dataGPU, dict):
        dataGPU = [dataGPU]

    for index, gpu in enumerate(dataGPU, start=1):

        print("=" * 50)
        print("GPU:", index)

        print("Name:", gpu["Name"])
        print("Manufacturer:", gpu["AdapterCompatibility"])
        print("Video Processor:", gpu["VideoProcessor"])

        print("VRAM:", bytesRead(gpu["AdapterRAM"]))

        print("Driver Version:", gpu["DriverVersion"])

        driverDate = gpu["DriverDate"]

        if driverDate:
            driverDate = str(driverDate)[:8]

            try:
                driverDate = datetime.strptime(
                    driverDate,
                    "%Y%m%d"
                ).strftime("%Y-%m-%d")
            except (ValueError, TypeError):
                driverDate = "Unknown"

        else:
            driverDate = "Unknown"

        print("Driver Date:", driverDate)

        print("Resolution:",
              gpu["CurrentHorizontalResolution"],
              "x",
              gpu["CurrentVerticalResolution"])

        print("Refresh Rate:",
              gpu["CurrentRefreshRate"],
              "Hz")

        print("Status:", gpu["Status"])

# Display Information
def showDisplayInfo():
    # Powershell Command For Display Info
    commandDisplay = """
    $monitors = Get-CimInstance -Namespace root\\wmi -ClassName WmiMonitorID

    $displayList = foreach ($monitor in $monitors) {

        $name = ($monitor.UserFriendlyName |
            Where-Object { $_ -ne 0 } |
            ForEach-Object { [char]$_ }) -join ""

        [PSCustomObject]@{
            Name = $name
            InstanceName = $monitor.InstanceName
        }
    }

    $displayList | ConvertTo-Json
    """

    resultDisplay = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandDisplay],
        capture_output=True,
        text=True
    )

    if resultDisplay.returncode != 0:
        print("PowerShell Error:")
        print(resultDisplay.stderr)
        return

    if not resultDisplay.stdout.strip():
        print("PowerShell returned no data.")
        return

    dataDisplay = json.loads(resultDisplay.stdout)

    if isinstance(dataDisplay, dict):
        dataDisplay = [dataDisplay]

    # Powershell Command For Resolution And Refresh Rate
    commandResolution = """
    Get-CimInstance Win32_VideoController |
    Where-Object {
        $_.CurrentHorizontalResolution -ne $null
    } |
    Select-Object CurrentHorizontalResolution,
                  CurrentVerticalResolution,
                  CurrentRefreshRate |
    ConvertTo-Json
    """

    resultResolution = subprocess.run(
        ["powershell", "-NoProfile", "-Command", commandResolution],
        capture_output=True,
        text=True
    )

    if resultResolution.returncode != 0:
        print("PowerShell Error:")
        print(resultResolution.stderr)
        return

    if not resultResolution.stdout.strip():
        print("Resolution information unavailable.")
        return

    dataResolution = json.loads(resultResolution.stdout)

    if isinstance(dataResolution, dict):
        dataResolution = [dataResolution]

    # Display Information
    for index, monitor in enumerate(dataDisplay, start=1):

        print("Monitor:", index)

        print("Name:", monitor["Name"])

        if index <= len(dataResolution):
            resolution = dataResolution[index - 1]

            print(
                "Resolution:",
                resolution["CurrentHorizontalResolution"],
                "x",
                resolution["CurrentVerticalResolution"]
            )

            print(
                "Refresh Rate:",
                resolution["CurrentRefreshRate"],
                "Hz"
            )

"""Format"""

# Format Byte To Readable
def bytesRead(value, suffix="B"):
    if value is None:
        return "N/A"

    value = float(value)

    for unit in ["", "K", "M", "G", "T", "P"]:
        if abs(value) < 1024.0:
            return f"{value:.2f}{unit}{suffix}"
        value /= 1024.0

    return f"{value:.2f}EB"

"""Save Infomartion"""

# Export System Information
def saveSystemInformation():

    desktopPath = Path.home() / "Desktop"
    filePath = desktopPath / "SystemInformations.md"

    functions = [
        ("Operating System", showOSInfo),
        ("CPU", showCPUInfo),
        ("RAM", showRAMInfo),
        ("RAM Usage", showRAMUsage),
        ("Disk Storage", showDiskInfo),
        ("Motherboard", showMotherBoardInfo),
        ("BIOS", showBIOSInfo),
        ("GPU", showGPUInfo),
        ("Display", showDisplayInfo)
    ]

    markdown = []

    markdown.append("# System Information")
    markdown.append("")
    markdown.append(
        f"Generated: {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S')}"
    )
    markdown.append("")

    for title, function in functions:

        output = io.StringIO()

        try:
            with redirect_stdout(output):
                function()

            result = output.getvalue().strip()

        except Exception as error:
            result = f"Error while collecting information: {error}"

        markdown.append(f"## {title}")
        markdown.append("")
        markdown.append("```text")
        markdown.append(result)
        markdown.append("```")
        markdown.append("")

    filePath.write_text(
        "\n".join(markdown),
        encoding="utf-8"
    )

    print("System information saved successfully.")
    print("File:", filePath)

if __name__ == "__main__":
    saveSystemInformation()
