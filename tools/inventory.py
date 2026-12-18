"""Generate a CycloneDX runtime inventory from this interpreter."""
import json,platform,sqlite3,ssl,sys
from pathlib import Path
assert platform.python_implementation()=="CPython"
parts=[("CPython",platform.python_version(),"application"),
       ("SQLite",sqlite3.sqlite_version,"library"),
       ("OpenSSL",ssl.OPENSSL_VERSION.split()[1],"library")]
components=[{"type":kind,"name":name,"version":ver,"bom-ref":name} for name,ver,kind in parts]
doc={"bomFormat":"CycloneDX","specVersion":"1.5","version":1,
     "metadata":{"component":{"name":"Campus Registration","version":"0.1.0","type":"application","bom-ref":"portal"}},
     "components":components,
     "dependencies":[{"ref":"portal","dependsOn":["CPython"]},{"ref":"CPython","dependsOn":["SQLite","OpenSSL"]},
                     {"ref":"SQLite","dependsOn":[]},{"ref":"OpenSSL","dependsOn":[]}]}
path=Path(sys.argv[1] if len(sys.argv)>1 else "evidence/sbom.cdx.json")
path.parent.mkdir(parents=True,exist_ok=True)
path.write_text(json.dumps(doc,indent=2)+"\n",encoding="utf-8")
print(parts)

