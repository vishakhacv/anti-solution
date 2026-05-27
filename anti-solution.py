import re

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from MainWindow import *
from Quarantine import *
from ScanWindow import *
from UpdateWindow import *
from ViewLogs import *

import sys
import os
from datetime import datetime
import glob
import shutil
import string
import subprocess
import resourses_rc


def GetApplicationDirectories():
    directories = []
    if getattr(sys, "frozen", False):
        directories.append(os.path.dirname(sys.executable))
    bundle_dir = getattr(sys, "_MEIPASS", "")
    if bundle_dir:
        directories.append(bundle_dir)
    directories.append(os.path.dirname(os.path.abspath(__file__)))
    directories.append(os.getcwd())
    return [d for i, d in enumerate(directories) if d and d not in directories[:i]]


def GetBundledClamAVDirectories():
    directories = []
    for base_dir in GetApplicationDirectories():
        directories.append(os.path.join(base_dir, "clamav"))
        directories.append(os.path.join(base_dir, "clamav_runtime"))
        directories.append(os.path.join(base_dir, "_internal", "clamav"))
        directories.append(os.path.join(base_dir, "_internal", "clamav_runtime"))
    return directories


def GetBundledClamAVDatabaseDirectory():
    for clamav_dir in GetBundledClamAVDirectories():
        database_dir = os.path.join(clamav_dir, "database")
        if os.path.isdir(database_dir):
            return database_dir
    return ""


def PrepareRuntimeDirectories():
    if getattr(sys, "frozen", False):
        os.chdir(os.path.dirname(sys.executable))
    for directory in ["Logs", "Quarantine"]:
        os.makedirs(os.path.join(os.getcwd(), directory), exist_ok=True)


def FindExecutable(program, env_names):
    executable = program
    if sys.platform == "win32" and not executable.endswith(".exe"):
        executable = executable + ".exe"

    for clamav_dir in GetBundledClamAVDirectories():
        path = FindExecutableInPath(clamav_dir, executable)
        if path:
            return path

    path = shutil.which(executable)
    if path:
        return path

    for env_name in env_names:
        env_path = os.environ.get(env_name)
        path = FindExecutableInPath(env_path, executable)
        if path:
            return path

    if sys.platform == "win32":
        candidates = [
            os.path.join(os.environ.get("ProgramFiles", ""), "ClamAV"),
            os.path.join(os.environ.get("ProgramFiles(x86)", ""), "ClamAV"),
            os.path.join(os.environ.get("ProgramData", ""), "ClamAV"),
            "C:\\ClamAV",
        ]
        for candidate in candidates:
            path = FindExecutableInPath(candidate, executable)
            if path:
                return path

    return ""


def FindExecutableInPath(path, executable):
    if not path:
        return ""
    if os.path.isfile(path) and os.path.basename(path).lower() == executable.lower():
        return path
    candidate = os.path.join(path, executable)
    if os.path.isfile(candidate):
        return candidate
    return ""


class ViewLogsWindow(QDialog):
    def __init__(self, parent=None):
        super(ViewLogsWindow, self).__init__(parent)
        self.ui = Ui_LogsWindow()
        self.ui.setupUi(self)
        self.setModal(True)
        self.WorkingDirectory = os.getcwd()
        self.QuarantineDirectory = self.WorkingDirectory + "/Quarantine/"
        self.LogsDirectory = self.WorkingDirectory + "/Logs/"

        self.model = QStandardItemModel()
        self.model.setHorizontalHeaderLabels(['File', 'Infection', 'Status'])
        self.ui.trvLogDetails.setModel(self.model)

        self.ui.cmbLogs.currentTextChanged.connect(self.GetLogDetails)
        self.ui.btnDeleteLog.clicked.connect(self.DeleteLog)
        self.virusfile = []
        self.infection = []
        self.virusnames = []

        # Create context menus for QTreeviews
        self.actionDelete = QAction("Delete file")
        self.actionDelete.setIcon(QIcon(":/clamguard/images/delete_virus32.png"))
        self.actionDelete.setIconVisibleInMenu(True)
        self.actionDelete.triggered.connect(self.DeleteFile)

        self.actionQuarantine = QAction(QIcon(":/clamguard/images/quarantine_virus32.png"), "Quarantine file")
        self.actionQuarantine.setIconVisibleInMenu(True)
        self.actionQuarantine.triggered.connect(self.QuarantineFile)

        self.ui.trvLogDetails.setContextMenuPolicy(Qt.CustomContextMenu)
        self.ui.trvLogDetails.customContextMenuRequested.connect(self.showContextMenuLogDetails)
        self.contextMenuLogDetails = QMenu()
        self.contextMenuLogDetails.addAction(self.actionDelete)
        self.contextMenuLogDetails.addAction(self.actionQuarantine)

        self.ui.btnClose.setIcon(QIcon(":/clamguard/images/close32.png"))

    def showContextMenuLogDetails(self, position):
        self.contextMenuLogDetails.exec_(self.ui.trvLogDetails.viewport().mapToGlobal(position))

    def QuarantineFile(self):
        try:
            # Get file from treeview
            model = self.ui.trvLogDetails.model()
            index = self.ui.trvLogDetails.currentIndex()
            file = model.data(model.index(index.row(), 0))
            dst = self.QuarantineDirectory

            shutil.copy(file, dst) # Move file to quarantine
            os.remove(file)
            self.GetLogDetails() # Refresh treeview

            msg = QMessageBox()
            msg.setIcon(QMessageBox.Information)
            msg.setText("Information")
            msg.setInformativeText('File was moved to Quarantine folder !')
            msg.setWindowTitle("Information")
            msg.exec_()
        except Exception as e:
            print("ERROR: " + str(e))

    def DeleteFile(self):
        try:
            # Get file from treeview
            model = self.ui.trvLogDetails.model()
            index = self.ui.trvLogDetails.currentIndex()
            file = model.data(model.index(index.row(), 0))

            os.remove(file) # Delete file
            self.GetLogDetails() # Refresh treeview

            msg = QMessageBox()
            msg.setIcon(QMessageBox.Information)
            msg.setText("Information")
            msg.setInformativeText('File was deleted !')
            msg.setWindowTitle("Information")
            msg.exec_()
        except Exception as e:
            print("ERROR: " + str(e))

    def DeleteLog(self):
        # Get current log from combo
        if self.ui.cmbLogs.count() > 0:
            try:
                os.remove(str(self.ui.cmbLogs.currentText())) # delete file

                model = self.ui.trvLogDetails.model()
                # Empty model
                if model.hasChildren():
                    model.removeRows(0, model.rowCount())

                self.ListLogs() # refresh combo
            except Exception as e:
                print("ERROR: " + str(e))

    def ListLogs(self):
        # Get log files from Log directory
        lst = glob.glob(self.LogsDirectory + "*.log")
        self.ui.cmbLogs.clear() # Reset list
        if len(lst) > 0:
            self.ui.cmbLogs.addItems(lst)

    def GetLogDetails(self):
        if self.ui.cmbLogs.count() > 0:
            # selectedLogIndex = self.ui.cmbLogs.currentIndex()
            selectedLogText = self.ui.cmbLogs.currentText()

            self.virusfile.clear()
            self.infection.clear()

            pattern = "FOUND"
            file = open(selectedLogText, "r")
            for line in file:
                if re.search(pattern, line):
                    spl = line.strip().split(':')
                    if sys.platform == "win32":
                        self.virusfile.append(spl[0]+":"+spl[1])
                        self.infection.append(spl[2].replace('FOUND', '').strip())
                    else:
                        self.virusfile.append(spl[0])
                        self.infection.append(spl[1].replace('FOUND', '').strip())
            file.close()

            self.FillTreeView()

    def FillTreeView(self):
        model = self.ui.trvLogDetails.model()
        # Empty model
        if model.hasChildren():
            model.removeRows(0, model.rowCount())
        # Empty virusnames[]
        if len(self.virusnames) > 0:
            self.virusnames.clear()

        # if there are viruses
        if len(self.virusfile) > 0:
            self.virusfile.reverse() # reverse list
            self.infection.reverse() # reverse list
            for v in self.virusfile: # for every virus in list
                model.insertRow(0)   # insert a row to model
                model.setData(model.index(0, 0), v) # insert data to model
                if os.path.isfile(str(v)):
                    model.setData(model.index(0, 2), "FOUND")  # insert data to model
                else:
                    model.setData(model.index(0, 2), "DELETED")  # insert data to model

            # Get viruses names
            self.virusfile.reverse()
            for vir in self.virusfile:
                if sys.platform == "win32":
                    virus = vir.split('\\')
                else:
                    virus = vir.split('/')

                self.virusnames.append(virus[::-1][0])

            # # test if virus is in quarantine
            r=0 #reset counter
            for q in self.virusnames:
                if os.path.isfile(str(self.QuarantineDirectory + q)):
                    model.setData(model.index(r, 2), "QUARANTINED")  # insert data to model
                r = r + 1  # set counter

            # fill infections to model
            r=0 #reset counter
            for i in self.infection: # for every infection in list
                model.setData(model.index(r, 1), i) # insert data to model
                r=r+1 # set counter

class UpdateWindow(QDialog):
    def __init__(self, parent=None):
        super(UpdateWindow, self).__init__(parent)
        self.ui = Ui_UpdateWindow()
        self.ui.setupUi(self)
        self.setModal(True)
        self.ui.btnClose.clicked.connect(self.closeUpdateWindow)
        self.proc = QProcess(self)
        self.proc.finished.connect(self.OnUpdateProcFinished)
        self.freshclam = self.InitFreshClam()  # Get freshclam binary
        self.ui.txtUpdate.setEnabled(False)
        self.ui.btnClose.setIcon(QIcon(":/clamguard/images/close32.png"))

    def OnUpdateWindowShow(self):
        self.FreshClam()  # Get new virus list

    def OnUpdateProcFinished(self, exitCode, exitStatus):
        self.ui.txtUpdate.append("------------------------")
        self.ui.txtUpdate.append("Update is finished!")
        self.ui.txtUpdate.append("exitCode: " + str(exitCode))
        self.ui.txtUpdate.append("exitStatus: " + str(exitStatus))
        self.ui.txtUpdate.append("------------------------")


    def FreshClam(self):
        self.ui.txtUpdate.clear()  # Initializing txtScan
        self.ui.txtUpdate.append("Initializing freshclam...")
        self.ui.txtUpdate.append("freshclam program is: " + self.freshclam)
        self.proc.readyReadStandardOutput.connect(self.on_readyReadStandardOutput)

        # Get platform system
        if sys.platform == "win32":
            self.ui.txtUpdate.append("System is windows...")
            self.proc.start(self.freshclam)
        else:
            self.ui.txtUpdate.append("System is posix...")
            # self.proc.start("sudo " + self.freshclam)
            self.proc.start("pkexec " + self.freshclam)

        self.ui.txtUpdate.append("Get fresh signatures...")

    @QtCore.pyqtSlot()
    def on_readyReadStandardOutput(self):
        text = self.proc.readAllStandardOutput().data().decode()
        self.ui.txtUpdate.append(text.strip())

    def InitFreshClam(self):
        # Find freshclam
        try:
            return FindExecutable("freshclam", ["FRESHCLAM_PATH", "CLAMAV_PATH", "CLAMAV_DIR"])
        except Exception as e:
            print("ERROR: " + str(e))

    def closeUpdateWindow(self):
        # check if proc is running
        try:
            if self.proc.state() == QProcess.ProcessState(2): # If proc RUNNING
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Critical)
                msg.setText("Error")
                msg.setInformativeText('Please wait update to finish before closing!')
                msg.setWindowTitle("Error")
                msg.exec_()
                return
            else:
                # proc is not running, close window
                self.close()
        except Exception as e:
            self.ui.txtUpdate.append("ERROR: " + str(e))
            self.close()


class ScanWindow(QDialog):
    def __init__(self, parent=None):
        super(ScanWindow, self).__init__(parent)
        self.ui = Ui_ScanWindow()
        self.ui.setupUi(self)
        self.setModal(True)
        self.ui.btnClose.clicked.connect(self.closeScanWindow)
        self.scanPath = ""  # Init scan path
        self.scanMode = "Custom Scan"
        self.scanTargets = []
        self.scanRunId = 0
        self.LogPath = ""  # Init log path
        self.FileListPath = ""
        self.scanOutput = ""
        self.lastTargetCount = 0
        self.clamdscan = self.InitClamdScan()
        self.clamscan = self.InitClamScan()  # Init path for clamscan
        self.command = self.InitCommand()
        self.proc = QProcess(self)
        self.proc.finished.connect(self.OnScanProcFinished)
        self.proc.readyReadStandardOutput.connect(self.on_readyReadStandardOutput)
        self.proc.readyReadStandardError.connect(self.on_readyReadStandardError)
        self.ui.btnCancelScan.clicked.connect(self.KillScan)
        self.ui.txtScan.setReadOnly(True)
        self.isCancel = False
        self.ui.btnClose.setIcon(QIcon(":/clamguard/images/close32.png"))
        self.ui.btnCancelScan.setIcon(QIcon(":/clamguard/images/exit32.png"))

    def OnScanProcFinished(self, exitCode=None, exitStatus=None):
        try:
            if self.isCancel:
                self.SetScanFinished("Scan cancelled", "The scan was stopped before it finished.", "warning")
                self.AddScanDetail("Delete log file...")
                os.remove(self.LogPath)
                self.isCancel = False
            else:
                self.ShowScanResult(exitCode)
            self.DeleteQuickScanFileList()
        except Exception as e:
            self.AddScanDetail("ERROR: " + str(e))

    def KillScan(self):
        try:
            if self.proc.state() == QProcess.ProcessState(QProcess.Running): # If proc RUNNING
                self.ui.lblScanStatus.setText("Cancelling scan...")
                self.AddScanDetail("Terminate scan...")
                self.proc.kill()
                self.AddScanDetail("Scan process is killed...")
                self.isCancel = True
            else:
                self.AddScanDetail("Scanner is not running...")
                self.isCancel = False
        except Exception as e:
            self.AddScanDetail("ERROR: " + str(e))

    @QtCore.pyqtSlot()
    def on_readyReadStandardOutput(self):
        text = self.proc.readAllStandardOutput().data().decode()
        self.AddScanDetail(text.strip())

    @QtCore.pyqtSlot()
    def on_readyReadStandardError(self):
        text = self.proc.readAllStandardError().data().decode()
        self.AddScanDetail(text.strip())

    def MakeScan(self):
        self.ResetScanView()
        self.scanRunId = self.scanRunId + 1
        self.command = self.InitCommand()
        if len(self.command) == 0:
            if self.clamscan == "" and self.clamdscan == "":
                self.SetScanFinished(
                    "Scanner not found",
                    "ClamAV could not be found. Please install ClamAV or add it to PATH.",
                    "error"
                )
            else:
                self.SetScanFinished("Nothing to scan", "No valid files or folders were found for this scan.", "warning")
            return
        program = self.command[0]
        args = self.command[1:]
        self.SetScanRunning(program)
        self.AddScanDetail("Scanner: " + program)
        self.AddScanDetail("Scan type: " + self.scanMode)
        self.AddScanDetail("Technical arguments: " + str(args))
        self.proc.start(program, args)
        self.AddScanDetail("Scanning started...")
        if self.scanMode == "Quick Scan" and self.FileListPath != "":
            self.AddScanDetail("Quick Scan is scanning a prioritized file list so it can finish normally.")

    def ResetScanView(self):
        self.scanOutput = ""
        self.ui.txtScan.clear()
        self.ui.progressScan.setRange(0, 0)
        self.ui.lblScanTitle.setText(self.scanMode)
        self.ui.lblScanStatus.setText("Preparing scan...")
        self.ui.lblScanSummary.setText("anti-solution is preparing the files to scan.")
        self.ui.lblScanSummary.setStyleSheet("")
        self.ui.btnCancelScan.setEnabled(True)
        self.AddScanDetail("Initializing ClamAV scan...")

    def SetScanRunning(self, program):
        scannerName = os.path.basename(program)
        self.ui.lblScanTitle.setText(self.scanMode)
        self.ui.lblScanStatus.setText("Scanning now...")
        self.ui.lblScanSummary.setText(
            self.GetFriendlyScanDescription() + "\nUsing " + scannerName + ". You can keep this window open while the scan runs."
        )
        self.ui.lblScanSummary.setStyleSheet("color: #1f4e79;")

    def SetScanFinished(self, title, message, level):
        self.ui.progressScan.setRange(0, 1)
        self.ui.progressScan.setValue(1)
        self.ui.lblScanTitle.setText(title)
        self.ui.lblScanStatus.setText("Finished")
        self.ui.lblScanSummary.setText(message)
        self.ui.btnCancelScan.setEnabled(False)
        if level == "success":
            self.ui.lblScanSummary.setStyleSheet("color: #1f7a1f;")
        elif level == "warning":
            self.ui.lblScanSummary.setStyleSheet("color: #9a6700;")
        elif level == "error":
            self.ui.lblScanSummary.setStyleSheet("color: #b42318;")
        else:
            self.ui.lblScanSummary.setStyleSheet("")

    def ShowScanResult(self, exitCode):
        infected = self.ExtractSummaryNumber("Infected files")
        scanned = self.ExtractSummaryNumber("Scanned files")
        errors = self.ExtractSummaryNumber("Total errors")
        duration = self.ExtractSummaryText("Time")

        if exitCode == 1 or infected > 0:
            message = "Threats were found. Open View Logs from the main window to review, quarantine, or delete infected files."
            message = message + self.FormatResultStats(scanned, infected, errors, duration)
            self.SetScanFinished("Threats found", message, "error")
            return

        if infected == 0 and errors > 0:
            message = "No threats were found, but " + self.FormatFileCount(errors) + " could not be scanned because Windows denied access or the file was locked."
            message = message + "\nThis is common for temporary system or installer files. Run anti-solution as Administrator if you want to reduce skipped files."
            message = message + self.FormatResultStats(scanned, infected, errors, duration)
            self.SetScanFinished("No threats found", message, "warning")
            return

        if exitCode == 0:
            message = "No threats were found in this scan."
            message = message + self.FormatResultStats(scanned, infected, errors, duration)
            self.SetScanFinished("No threats found", message, "success")
            return

        message = "The scan did not complete successfully. Please check the technical details below."
        message = message + self.FormatResultStats(scanned, infected, errors, duration)
        self.SetScanFinished("Scan needs attention", message, "warning")

    def FormatResultStats(self, scanned, infected, errors, duration):
        parts = []
        if scanned >= 0:
            parts.append("Scanned files: " + str(scanned))
        if infected >= 0:
            parts.append("Threats found: " + str(infected))
        if errors > 0:
            parts.append("Skipped files: " + str(errors))
        if duration != "":
            parts.append("Time: " + duration)
        if len(parts) == 0:
            return ""
        return "\n" + " | ".join(parts)

    def FormatFileCount(self, count):
        if count == 1:
            return "1 file"
        return str(count) + " files"

    def ExtractSummaryNumber(self, label):
        text = self.ExtractSummaryText(label)
        if text == "":
            return -1
        try:
            return int(text.split()[0])
        except Exception:
            return -1

    def ExtractSummaryText(self, label):
        pattern = label + ":"
        for line in self.scanOutput.splitlines():
            if line.strip().startswith(pattern):
                return line.split(":", 1)[1].strip()
        return ""

    def AddScanDetail(self, text):
        if text == "":
            return
        self.scanOutput = self.scanOutput + text + "\n"
        self.ui.txtScan.append(text)

    def GetFriendlyScanDescription(self):
        if self.scanMode == "Quick Scan":
            return "Quick Scan checks common places where downloaded or startup threats are usually found."
        if self.scanMode == "Full Scan":
            return "Full Scan checks all available drives. This can take a long time on large disks."
        return "Custom Scan checks the selected file or folder."

    def GetTimestampLogName(self):
        dateTimeObj = datetime.now()
        f = str(dateTimeObj.year) + "_" + str(dateTimeObj.month) + "_" + str(dateTimeObj.day) + "_" + str(
            dateTimeObj.hour) + "_" + str(dateTimeObj.minute) + "_" + str(dateTimeObj.second)
        return f

    def InitCommand(self):
        # Format Log file name
        name = os.getcwd() + "/Logs/" + self.GetTimestampLogName() + str(".log")
        self.LogPath = name

        targets = self.GetScanTargets()
        scanner = self.GetScannerProgram()
        if len(targets) == 0 or scanner == "":
            return []

        if self.scanMode == "Quick Scan":
            self.FileListPath = self.CreateQuickScanFileList(targets)
            if self.FileListPath == "":
                return []
            cmd = [scanner, "-i", "-l", name]
            cmd.extend(self.GetScanOptions(scanner))
            cmd.extend(self.GetDatabaseOptions(scanner))
            cmd.append("--file-list=" + self.FileListPath)
            return cmd

        cmd = [scanner, "-i", "-l", name]
        cmd.extend(self.GetScanOptions(scanner))
        cmd.extend(self.GetDatabaseOptions(scanner))
        if not os.path.basename(scanner).lower().startswith("clamdscan"):
            cmd.append("-r")
        cmd.extend(targets)
        return cmd

    def GetScanOptions(self, scanner=None):
        if scanner and os.path.basename(scanner).lower().startswith("clamdscan"):
            return ["--multiscan"]
        if self.scanMode == "Quick Scan":
            return [
                "--max-filesize=10M",
                "--max-scansize=30M",
                "--exclude-dir=(^|[\\\\/])(node_modules|\\.git|__pycache__|Cache|Code Cache|GPUCache|\\.cache)([\\\\/]|$)",
            ]
        return []

    def GetDatabaseOptions(self, scanner=None):
        if scanner and os.path.basename(scanner).lower().startswith("clamdscan"):
            return []
        database_dir = GetBundledClamAVDatabaseDirectory()
        if database_dir != "":
            return ["--database=" + database_dir]
        return []

    def GetScannerProgram(self):
        if self.scanMode == "Quick Scan":
            return self.clamscan
        if self.clamdscan != "" and self.IsClamdAvailable():
            return self.clamdscan
        return self.clamscan

    def IsClamdAvailable(self):
        try:
            if self.clamdscan == "":
                return False
            result = subprocess.run(
                [self.clamdscan, "--ping=1"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=2
            )
            return result.returncode == 0
        except Exception:
            return False

    def GetScanTargets(self):
        if self.scanMode == "Quick Scan":
            return self.GetQuickScanTargets()
        if self.scanMode == "Full Scan":
            return self.GetFullScanTargets()
        return self.NormalizeScanTargets([self.scanPath])

    def NormalizeScanTargets(self, targets):
        normalized = []
        for target in targets:
            if target == "":
                continue
            if sys.platform == "win32":
                target = target.replace("/", "\\")
            if os.path.isdir(target) or os.path.isfile(target):
                if target not in normalized:
                    normalized.append(target)
        return normalized

    def GetQuickScanTargets(self):
        targets = []
        home = os.path.expanduser("~")
        for folder in ["Desktop", "Downloads", "Documents"]:
            targets.append(os.path.join(home, folder))
        if sys.platform == "win32":
            for env in ["TEMP", "TMP"]:
                path = os.environ.get(env)
                if path:
                    targets.append(path)
            appdata = os.environ.get("APPDATA")
            if appdata:
                targets.append(os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup"))
            programdata = os.environ.get("ProgramData")
            if programdata:
                targets.append(os.path.join(programdata, "Microsoft", "Windows", "Start Menu", "Programs", "StartUp"))
        else:
            targets.extend(["/tmp", "/var/tmp"])
            targets.append(os.path.join(home, ".config", "autostart"))
        return self.NormalizeScanTargets(targets)

    def CreateQuickScanFileList(self, targets):
        files = self.GetQuickScanFiles(targets)
        if len(files) == 0:
            return ""

        path = os.path.join(os.getcwd(), "Logs", self.GetTimestampLogName() + "_quickscan_files.txt")
        try:
            file = open(path, "w", encoding="utf-8")
            for item in files:
                file.write(item + "\n")
            file.close()
            return path
        except Exception as e:
            self.AddScanDetail("ERROR: " + str(e))
            return ""

    def GetQuickScanFiles(self, targets):
        risky_extensions = [
            ".exe", ".dll", ".scr", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".jse", ".wsf",
            ".msi", ".com", ".hta", ".lnk", ".docm", ".xlsm", ".pptm"
        ]
        max_files = 500
        max_file_size = 10 * 1024 * 1024
        candidates = []

        for target in targets:
            if os.path.isfile(target):
                try:
                    stat = os.stat(target)
                    candidates.append((stat.st_mtime, target))
                except Exception:
                    continue
                continue
            for root, dirs, files in os.walk(target):
                dirs[:] = [d for d in dirs if not self.ShouldSkipQuickScanDir(d)]
                for name in files:
                    ext = os.path.splitext(name)[1].lower()
                    if ext not in risky_extensions:
                        continue
                    path = os.path.join(root, name)
                    try:
                        stat = os.stat(path)
                        if stat.st_size <= max_file_size:
                            candidates.append((stat.st_mtime, path))
                    except Exception:
                        continue

        candidates.sort(reverse=True)
        return [path for mtime, path in candidates[:max_files]]

    def ShouldSkipQuickScanDir(self, dirname):
        name = dirname.lower()
        skip_dirs = [
            "node_modules", ".git", "__pycache__", "cache", "code cache", "gpucache", ".cache", "__macosx"
        ]
        if name in skip_dirs:
            return True
        if name.endswith(".tmp.dir") or name.endswith(".tmp"):
            return True
        return False

    def DeleteQuickScanFileList(self):
        try:
            if self.FileListPath != "" and os.path.isfile(self.FileListPath):
                os.remove(self.FileListPath)
            self.FileListPath = ""
        except Exception as e:
            self.AddScanDetail("ERROR: " + str(e))

    def GetFullScanTargets(self):
        if sys.platform == "win32":
            targets = []
            for drive in string.ascii_uppercase:
                path = drive + ":\\"
                if os.path.exists(path):
                    targets.append(path)
            return self.NormalizeScanTargets(targets)
        return self.NormalizeScanTargets(["/"])

    def InitClamScan(self):
        # Find clamscan
        try:
            return FindExecutable("clamscan", ["CLAMSCAN_PATH", "CLAMAV_PATH", "CLAMAV_DIR"])
        except Exception as e:
            print("ERROR: " + str(e))

    def InitClamdScan(self):
        # Find clamdscan
        try:
            return FindExecutable("clamdscan", ["CLAMDSCAN_PATH", "CLAMAV_PATH", "CLAMAV_DIR"])
        except Exception as e:
            print("ERROR: " + str(e))

    def IsScanPathDir(self):
        try:
            return os.path.isdir(self.scanPath)
        except Exception as e:
            print("ERROR: " + str(e))

    def IsScanPathFile(self):
        try:
            return os.path.isfile(self.scanPath)
        except Exception as e:
            print("ERROR: " + str(e))

    def closeScanWindow(self):
        # check if proc is running
        try:
            if self.proc.state() == QProcess.ProcessState(2): # If proc RUNNING
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Critical)
                msg.setText("Error")
                msg.setInformativeText('Please terminate scan before closing!')
                msg.setWindowTitle("Error")
                msg.exec_()
                return
            else:
                # proc is not running, close window
                self.close()
        except Exception as e:
            self.AddScanDetail("ERROR: " + str(e))
            self.close()


class QuarantineWindow(QDialog):
    def __init__(self, parent=None):
        super(QuarantineWindow, self).__init__(parent)
        self.ui = Ui_QuarantineWindow()
        self.ui.setupUi(self)
        self.setModal(True)
        self.ui.btnClose.setIcon(QIcon(":/clamguard/images/close32.png"))
        # Set dirs
        self.WorkingDirectory = os.getcwd()
        self.QuarantineDirectory = self.WorkingDirectory + "/Quarantine/"
        # Setup trvQuarantine
        self.ui.trvQuarantine.model = QFileSystemModel()
        self.ui.trvQuarantine.model.setRootPath("")
        self.ui.trvQuarantine.setModel(self.ui.trvQuarantine.model)
        self.ui.trvQuarantine.setRootIndex(self.ui.trvQuarantine.model.index(self.QuarantineDirectory))
        self.ui.trvQuarantine.setAnimated(False)
        self.ui.trvQuarantine.setIndentation(20)
        self.ui.trvQuarantine.setSortingEnabled(True)
        # Create context menus for QTreeviews
        self.actionDelete = QAction(QIcon(":/clamguard/images/delete_virus32.png"), "Delete selected")
        self.actionDelete.triggered.connect(self.DeleteSelected)

        self.ui.trvQuarantine.setContextMenuPolicy(Qt.CustomContextMenu)
        self.ui.trvQuarantine.customContextMenuRequested.connect(self.showContextMenu)
        self.contextMenu = QMenu()
        self.contextMenu.addAction(self.actionDelete)

        self.VirusPath=""
        self.ui.trvQuarantine.clicked.connect(self.getVirusPath)

    def getVirusPath(self, index):
        # Get path from local dirs
        self.VirusPath = self.ui.trvQuarantine.model.filePath(index)

    def DeleteSelected(self):
        try:
            if not QFile(self.VirusPath).exists():
                return
            else:
                #delete virus
                os.remove(self.VirusPath)
        except Exception as e:
            print("ERROR: " + str(e))

    def showContextMenu(self, position):
        self.contextMenu.exec_(self.ui.trvQuarantine.viewport().mapToGlobal(position))


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super(MainWindow, self).__init__(parent)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        # Quarantine form
        self.frmQuarantine = QuarantineWindow()
        self.frmQuarantine.setWindowFlags(Qt.WindowCloseButtonHint | Qt.WindowMinimizeButtonHint)
        self.ui.btnViewQuarantine.clicked.connect(self.showQuarantine)

        # Scan form
        self.frmScan = ScanWindow()
        self.frmScan.setWindowFlags(Qt.WindowMinimizeButtonHint)
        self.ui.btnQuickScan.clicked.connect(self.showQuickScanWindow)
        self.ui.btnFullScan.clicked.connect(self.showFullScanWindow)
        self.ui.btnScan.clicked.connect(self.showCustomScanWindow)

        # UpdateWindow form
        self.frmUpdate = UpdateWindow()
        self.frmUpdate.setWindowFlags(Qt.WindowMinimizeButtonHint)
        self.ui.btnUpdate.clicked.connect(self.showUpdateWindow)

        # ViewLlogs form
        self.frmViewLogs = ViewLogsWindow()
        self.frmViewLogs.setWindowFlags(Qt.WindowCloseButtonHint | Qt.WindowMinimizeButtonHint)
        self.ui.btnViewLogs.clicked.connect(self.showViewLogsWindow)

        # Init trvSystem
        self.scanPath = ""  # Init scan path
        self.ui.trvSystem.clicked.connect(self.getScanPath)
        self.get_discs()

        # Set icons
        self.ui.btnScan.setIcon(QIcon(":/clamguard/images/scan32.png"))
        self.ui.btnQuickScan.setIcon(QIcon(":/clamguard/images/scan32.png"))
        self.ui.btnFullScan.setIcon(QIcon(":/clamguard/images/scan32.png"))
        self.ui.btnUpdate.setIcon(QIcon(":/clamguard/images/update32.png"))
        self.ui.btnViewLogs.setIcon(QIcon(":/clamguard/images/log32.png"))
        self.ui.btnViewQuarantine.setIcon(QIcon(":/clamguard/images/quarantine_virus32.png"))

    def getScanPath(self, index):
        # Get path from local dirs
        self.scanPath = self.ui.trvSystem.model.filePath(index)
        self.frmScan.scanPath = self.scanPath

    def get_discs(self):
        self.ui.trvSystem.model = QFileSystemModel()
        self.ui.trvSystem.model.setRootPath("")
        self.ui.trvSystem.setModel(self.ui.trvSystem.model)
        self.ui.trvSystem.setAnimated(False)
        self.ui.trvSystem.setIndentation(20)
        self.ui.trvSystem.sortByColumn(0, 0)
        self.ui.trvSystem.setSortingEnabled(True)
        self.ui.trvSystem.setColumnWidth(0, 200)

    def showQuarantine(self):
        self.frmQuarantine.show()

    def startScan(self, mode):
        self.frmScan.scanMode = mode
        self.frmScan.show()
        QApplication.processEvents()
        self.frmScan.MakeScan()

    def showQuickScanWindow(self):
        self.frmScan.scanPath = ""
        self.startScan("Quick Scan")

    def showFullScanWindow(self):
        self.frmScan.scanPath = ""
        self.startScan("Full Scan")

    def showCustomScanWindow(self):
        if self.scanPath == "":
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Critical)
            msg.setText("Error")
            msg.setInformativeText('Please select a folder or a file to scan!')
            msg.setWindowTitle("Error")
            msg.exec_()
            return

        self.frmScan.scanPath = self.scanPath
        self.startScan("Custom Scan")

    def showUpdateWindow(self):
        self.frmUpdate.show()
        self.frmUpdate.OnUpdateWindowShow()

    def showViewLogsWindow(self):
        self.frmViewLogs.ListLogs()
#        self.frmViewLogs.GetLogDetails()
        self.frmViewLogs.show()


if __name__ == '__main__':
    PrepareRuntimeDirectories()
    app = QApplication(sys.argv)
    app.setAttribute(Qt.AA_DontShowIconsInMenus, False)
    w = MainWindow()
    #   Disable maximize window button
    w.setWindowFlags(Qt.WindowCloseButtonHint | Qt.WindowMinimizeButtonHint)
    w.show()
    sys.exit(app.exec_())
