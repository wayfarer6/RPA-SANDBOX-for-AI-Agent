# Microsoft Office format demo outputs

Here are three synthetic samples exported from LibreOffice on an Ubuntu Podman guest hosted on a Mac:

- [Word DOCX](word-demo.docx): two Writer paragraphs.
- [Excel XLSX](excel-demo.xlsx): the live `SUM(B2:B4)` formula and cached result of 1640.
- [PowerPoint PPTX](powerpoint-demo.pptx): two Impress slides in order.

The export used LibreOffice's UNO CLI and was verified by reopening the files in LibreOffice and checking their OOXML contents. These examples do not verify Microsoft Office applications or the RPA GUI export workflow. See [PR #8](https://github.com/wayfarer6/RPA-SANDBOX-for-AI-Agent/pull/8) for workflow development.
