"""Apply the two exact packaging proposals to in-memory copies only."""
from trial import require

def swap(old,mark,content):
    require(old.count(mark)==1,'unexpected source: '+repr(mark))
    return old.replace(mark,content,1)

WIN_OPTION = r'LicenseFile={#SourcePath}Anamorph-EULA.txt'
WIN_GUARD = """function InitializeSetup(): Boolean;
begin
  Result := not WizardSilent;
  if not Result then
    Log('An interactive licence decision is required.');
end;
"""

def inno(old,termsha):
    s=swap(old,'[Setup]\n','[Setup]\n'+WIN_OPTION+'\n')
    guard="""#ifndef AppVersion
"""
    # LicenseFile is required. Include a build-time identity check on the reviewed file.
    s=swap(s,guard,"""#if GetSHA256OfFile(SourcePath + "Anamorph-EULA.txt") != "@DIGEST@"
  #error Missing or mismatched installer agreement
#endif
""".replace('@DIGEST@',termsha)+guard)
    return swap(s,'procedure InitializeWizard;',WIN_GUARD+'\nprocedure InitializeWizard;')

MAC_ELEMENT='<license file="Anamorph-EULA.txt" mime-type="text/plain"/>'
def mac(old,termsha):
    s=swap(old,'<title>Anamorph</title>','<title>Anamorph</title>\n    '+MAC_ELEMENT)
    pre="""TERMS="$(cd "$(dirname "$0")" && pwd)/Anamorph-EULA.txt"
test -s "$TERMS" || { echo "Missing installer agreement" >&2; exit 1; }
mkdir "$WORK/licence"
cp "$TERMS" "$WORK/licence/Anamorph-EULA.txt"
test "$(shasum -a 256 "$WORK/licence/Anamorph-EULA.txt" | awk '{print $1}')" = "@DIGEST@" || {
    echo "Wrong installer agreement" >&2
    exit 1
}
""".replace('@DIGEST@',termsha)
    s=swap(s,'productbuild --distribution',pre+'productbuild --resources "$WORK/licence" --distribution')
    s=swap(s,'pkgutil --expand "$OUT" "$WORK/expanded"','''pkgutil --expand "$OUT" "$WORK/expanded"
python3 -I - "$WORK/expanded/Distribution" <<'VERIFY_LICENSE'
import sys
from xml.etree import ElementTree as ET
root=ET.parse(sys.argv[1]).getroot()
matches=root.findall('.//license')
expected={'file':'Anamorph-EULA.txt','mime-type':'text/plain'}
if (len(matches)!=1 or root.find('license') is not matches[0]
        or matches[0].attrib!=expected or len(matches[0])
        or (matches[0].text or '').strip()):
    raise SystemExit('Wrong installer license reference')
VERIFY_LICENSE
cmp "$WORK/licence/Anamorph-EULA.txt" "$WORK/expanded/Resources/Anamorph-EULA.txt"''')
    return s
