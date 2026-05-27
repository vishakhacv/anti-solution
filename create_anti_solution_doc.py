import html
import os
import zipfile


OUTPUT_PATH = r"E:\compressor\anti-solution-antivirus-documentation.docx"


def esc(text):
    return html.escape(text, quote=False)


def paragraph(text="", style=None):
    p_style = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    lines = text.split("\n")
    runs = []
    for index, line in enumerate(lines):
        if index:
            runs.append("<w:r><w:br/></w:r>")
        runs.append(f"<w:r><w:t>{esc(line)}</w:t></w:r>")
    return f"<w:p>{p_style}{''.join(runs)}</w:p>"


def bullet(text):
    return (
        '<w:p><w:pPr><w:pStyle w:val="ListParagraph"/>'
        '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
        f"<w:r><w:t>{esc(text)}</w:t></w:r></w:p>"
    )


def code_block(text):
    runs = []
    for index, line in enumerate(text.split("\n")):
        if index:
            runs.append("<w:r><w:br/></w:r>")
        runs.append(
            '<w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>'
            '<w:sz w:val="19"/></w:rPr>'
            f"<w:t xml:space=\"preserve\">{esc(line)}</w:t></w:r>"
        )
    return (
        '<w:p><w:pPr><w:shd w:fill="F3F4F6"/>'
        '<w:spacing w:before="120" w:after="120"/></w:pPr>'
        f"{''.join(runs)}</w:p>"
    )


def heading(text, level):
    return paragraph(text, f"Heading{level}")


def build_document_xml():
    architecture = """+------------------------------+
| User Interface (PyQt5)      |
| MainWindow + ScanWindow     |
+---------------+--------------+
                |
                v
+------------------------------+
| Scan Controller              |
| mode, targets, result parser |
+---------------+--------------+
                |
                v
+------------------------------+
| ClamAV Runtime               |
| clamscan / clamdscan         |
+---------------+--------------+
                |
                v
+------------------------------+
| Logs, Quarantine, Database   |
| bundled _internal/clamav     |
+------------------------------+"""

    critical_function = """def InitCommand(self):
    name = os.getcwd() + "/Logs/" + self.GetTimestampLogName() + ".log"
    self.LogPath = name

    targets = self.GetScanTargets()
    scanner = self.GetScannerProgram()
    if len(targets) == 0 or scanner == "":
        return []

    if self.scanMode == "Quick Scan":
        self.FileListPath = self.CreateQuickScanFileList(targets)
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
    return cmd"""

    data_flow = """Quick Scan operation:
1. User clicks Quick Scan in MainWindow.
2. ScanWindow sets scanMode = "Quick Scan" and prepares the UI.
3. GetQuickScanTargets selects high-risk locations such as Downloads, Documents, Temp, and Startup.
4. GetQuickScanFiles filters to risky extensions, limits files to 10 MB, skips cache/dev/temp installer folders, and caps the list at 500 files.
5. InitCommand builds a ClamAV command using --file-list and bundled database options.
6. QProcess runs clamscan without freezing the PyQt UI.
7. Raw ClamAV output is captured, parsed by ShowScanResult, and converted into a user-friendly result such as No threats found, Threats found, or No threats found with skipped files.
8. Logs remain available for review, quarantine, or delete actions."""

    body = []
    body.append(heading("anti-solution Antivirus Solution Documentation", 1))
    body.append(paragraph("Generated for the packaged anti-solution desktop antivirus application."))

    body.append(heading("Section 1: Context (Brief)", 1))
    body.append(heading("One-Paragraph Description", 2))
    body.append(paragraph(
        "anti-solution is a Windows desktop antivirus-style scanning application built with Python and PyQt5, powered by a bundled ClamAV runtime. "
        "It provides Quick Scan, Full Scan, and Custom Scan workflows, runs scans asynchronously through QProcess so the interface remains responsive, "
        "stores scan logs locally, and presents results in normal user language while preserving technical ClamAV details for troubleshooting."
    ))
    body.append(heading("Primary Technical Constraints", 2))
    for item in [
        "The packaged app must run independently on another user's PC, so ClamAV executables, DLLs, configuration files, certificates, and virus databases are bundled in the PyInstaller output.",
        "Raw ClamAV output is developer-oriented, so the UI must parse scan summaries and convert permission issues, skipped files, and threats into understandable messages.",
        "Full disk scanning can be slow and permission-limited on Windows; the app must avoid freezing the UI and must handle locked files gracefully.",
        "Quick Scan must finish in a practical time, so it scans a prioritized file list instead of recursively scanning entire user folders.",
        "The app should prefer bundled ClamAV paths before PATH/system installs to avoid setup problems on user machines."
    ]:
        body.append(bullet(item))

    body.append(heading("Section 2: Technical Implementation (Detailed)", 1))
    body.append(heading("Architecture Diagram", 2))
    body.append(code_block(architecture))
    body.append(paragraph(
        "The PyQt5 interface delegates scan requests to a ScanWindow controller, which builds mode-specific ClamAV commands and starts them through QProcess. "
        "The ClamAV runtime is bundled inside the packaged application, while logs and quarantine folders are created beside the running executable."
    ))

    body.append(heading("Code Walk-Through of One Critical Function", 2))
    body.append(paragraph(
        "The critical function is InitCommand in anti-solution.py. It converts the selected scan mode into a concrete ClamAV command while choosing scanner options, log location, database path, and scan targets."
    ))
    body.append(code_block(critical_function))
    for item in [
        "It creates a timestamped log file under Logs so every scan has a durable audit trail.",
        "It calls GetScanTargets and GetScannerProgram so scan-mode decisions and scanner availability are isolated from command construction.",
        "For Quick Scan, it creates a file-list and uses --file-list to scan only prioritized risky files.",
        "For Custom and Full Scan, it scans the selected path or all available drives, using recursive mode for clamscan and multiscan for clamdscan.",
        "It appends bundled database options for clamscan so packaged installs do not depend on a global ClamAV database."
    ]:
        body.append(bullet(item))

    body.append(heading("Data Flow for One Key Operation", 2))
    body.append(code_block(data_flow))

    body.append(heading("Section 3: Technical Decisions (Core)", 1))
    body.append(heading("Two Significant Technology Choices with Trade-Offs", 2))
    body.append(bullet(
        "PyQt5 for the desktop UI: it gives a native-feeling Windows interface, mature widgets, and QProcess integration. The trade-off is that generated UI files and manual geometry management are harder to maintain than a modern layout-driven UI framework."
    ))
    body.append(bullet(
        "Bundled ClamAV with PyInstaller one-folder packaging: it lets users run anti-solution independently without installing ClamAV or editing PATH. The trade-off is a larger distribution folder and the need to refresh bundled signature databases through packaging or an update workflow."
    ))

    body.append(heading("Scaling Bottleneck and Mitigation Strategy", 2))
    body.append(paragraph(
        "The main scaling bottleneck is full-disk scanning: large drives, archives, locked Windows files, and deep directory trees can make scans slow and produce permission warnings. "
        "The mitigation is to keep Quick Scan bounded with file-type, file-size, folder-skip, and file-count limits; use QProcess so the UI remains responsive; prefer clamdscan when the daemon is available for repeated larger scans; and show skipped-file summaries rather than treating locked files as malware detections."
    ))

    body.append(heading("Section 4: Learning & Iteration (Concise)", 1))
    body.append(heading("One Technical Mistake and What You Learned", 2))
    body.append(paragraph(
        "A key mistake was initially treating Quick Scan as a smaller recursive directory scan with a five-minute kill timer. The better lesson was that a quick scan should be designed to complete naturally by reducing and prioritizing the workload, not by terminating an oversized scan after a fixed time."
    ))
    body.append(heading("One Thing I Would Do Differently Today", 2))
    body.append(paragraph(
        "I would introduce structured scan records, preferably SQLite or JSON, earlier in the design. That would make scan history, quarantine actions, result summaries, and future reporting easier than parsing raw ClamAV log text after the fact."
    ))

    body_xml = "".join(body)
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    {body_xml}
    <w:sectPr>
      <w:pgSz w:w="12240" w:h="15840"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/>
    </w:sectPr>
  </w:body>
</w:document>"""


def styles_xml():
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:rPr><w:rFonts w:ascii="Aptos" w:hAnsi="Aptos"/><w:sz w:val="22"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>
    <w:pPr><w:spacing w:before="360" w:after="160"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="32"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/>
    <w:pPr><w:spacing w:before="220" w:after="100"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="26"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="ListParagraph">
    <w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr>
  </w:style>
</w:styles>"""


def numbering_xml():
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="0">
    <w:lvl w:ilvl="0">
      <w:start w:val="1"/>
      <w:numFmt w:val="bullet"/>
      <w:lvlText w:val="•"/>
      <w:lvlJc w:val="left"/>
      <w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr>
    </w:lvl>
  </w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>
</w:numbering>"""


def write_docx(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
</Types>"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
    document_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
</Relationships>"""

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", content_types)
        docx.writestr("_rels/.rels", rels)
        docx.writestr("word/_rels/document.xml.rels", document_rels)
        docx.writestr("word/document.xml", build_document_xml())
        docx.writestr("word/styles.xml", styles_xml())
        docx.writestr("word/numbering.xml", numbering_xml())


if __name__ == "__main__":
    write_docx(OUTPUT_PATH)
    print(OUTPUT_PATH)
