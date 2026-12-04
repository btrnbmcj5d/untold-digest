import json,re,hashlib,os,urllib.request as U
from datetime import datetime,timezone
P="docs/watch.json"
S=json.load(open(P)) if os.path.exists(P) else {}
W=[("Dirt Freckles submissions","poetry","https://dirtfreckleslitmag.wixsite.com/dirt-freckles-1/submissions"),("NewPages calls for submissions","poetry","https://www.newpages.com/classifieds/calls-for-submissions/"),("Chill Subs blog","poetry","https://www.chillsubs.com/blog"),("Sub Club archive","poetry","https://subclub.substack.com/archive"),("AGNI submit","poetry","https://agnionline.bu.edu/submit/"),("New England Review submit","poetry","https://www.nereview.com/submit/"),("Georgia Review submissions","poetry","https://thegeorgiareview.com/submissions/"),("Massachusetts Review submissions","poetry","https://www.massreview.org/submissions"),("Yale Review submit","poetry","https://yalereview.org/submit"),("Fargo-Moorhead Builders Exchange","concrete","https://www.fmbx.org/"),("Ephemeris Latin news","latin","https://ephemeris.alcuinus.net/"),("NovaRoma Latin resources","latin","https://www.novaroma.org/"),("Fermilab news","atom","https://news.fnal.gov/"),("Symmetry Magazine","atom","https://www.symmetrymagazine.org/"),("CERN news","atom","https://home.cern/news")]
exec("def g(u):\n try:\n  t=U.urlopen(U.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=25).read().decode('utf8','ignore')\n  t=re.sub(r'(?s)<script.*?</script>|<style.*?</style>|<[^>]+>',' ',t)\n  t=re.sub(r'[0-9\\s]+',' ',t)\n  return hashlib.md5(t.encode()).hexdigest()\n except Exception as e:\n  return None")
R=[(n,s,u,g(u)) for n,s,u in W]
exec("o=[]\nfor n,s,u,x in R:\n k=S.get(u)\n st='UNREACHABLE' if x is None else ('BASELINE' if k is None else ('CHANGED' if k!=x else 'same'))\n o.append((st,n,s,u))\n if x: S[u]=x")
open("docs/watch.txt","w").write("Pages watched for changes ("+datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%MZ")+"). CHANGED = page text changed since the last run, open it. BASELINE = first look. UNREACHABLE = fetch failed.\n\n"+"\n".join(f"[{a}] {b} ({c}) {d}" for a,b,c,d in sorted(o,key=lambda z:z[0]!="CHANGED")))
json.dump(S,open(P,"w"))
open("docs/index.txt","a").write("watch.txt (changed watched pages)\n")
