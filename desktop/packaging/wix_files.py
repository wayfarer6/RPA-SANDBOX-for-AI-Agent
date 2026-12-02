"""Generate stable per-user MSI components from the staged payload."""
from hashlib import sha256
from pathlib import Path
import sys
from uuid import UUID, uuid5
from xml.etree import ElementTree as ET

payload, output = map(Path, sys.argv[1:3])
electron = sys.argv[3:] == ["--electron"]
registry = r"Software\RPA Sandbox\Electron\Files" if electron else r"Software\RPA Sandbox\Desktop\Files"
namespace = UUID("eb59b3c5-6ec3-4f58-a445-16e615f50969")
wix = ET.Element("Wix", xmlns="http://schemas.microsoft.com/wix/2006/wi")
fragment = ET.SubElement(wix, "Fragment")
root = ET.SubElement(fragment, "DirectoryRef", Id="INSTALLDIR")
group = ET.SubElement(fragment, "ComponentGroup", Id="DesktopFiles")
directories = {payload: ("INSTALLDIR", root)}
for path in sorted(payload.rglob("*")):
    relative = path.relative_to(payload).as_posix()
    key = sha256(relative.encode()).hexdigest()[:32]
    parent_id, parent = directories[path.parent]
    if path.is_dir():
        identifier = "D" + key
        directories[path] = (identifier, ET.SubElement(parent, "Directory", Id=identifier, Name=path.name))
        continue
    component = ET.SubElement(parent, "Component", Id="C" + key, Guid=str(uuid5(namespace, ("electron/" if electron else "") + relative)))
    ET.SubElement(component, "File", Id="F" + key, Source=str(path))
    ET.SubElement(component, "RegistryValue", Root="HKCU", Key=registry,
                  Name=key, Type="integer", Value="1", KeyPath="yes")
    ET.SubElement(group, "ComponentRef", Id="C" + key)
    if relative == "RPA-Sandbox.exe":
        launcher = component
for identifier, _ in directories.values():
    ET.SubElement(launcher, "RemoveFolder", Id="Remove" + identifier, Directory=identifier, On="uninstall")
ET.ElementTree(wix).write(output, encoding="utf-8", xml_declaration=True)
