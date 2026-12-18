"""Compare isolated engine output with fixed web-platform-tests vectors."""
import hashlib, json, re, subprocess, sys, tempfile, uuid
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REV = 'd86d515640bf6a6721575865ff112bab29da9952'
IMAGE = 'python@sha256:2dafa4c95926379dcc636436837cce19e084c7c42cf65f141e011529febca06e'
MODULES = ('tree','url','color','paint')

def vectors(directory):
    groups = {k: [] for k in MODULES}
    for line in (HERE/'inputs.sha256').read_text().splitlines():
        digest, name = line.split()
        path = directory/name
        if not path.exists():
            folder = {'html':'css/css-color/parsing','json':'url/resources',
                      'dat':'html/syntax/parsing/resources'}[name.split('.')[-1]]
            path.write_bytes(urlopen(f'https://raw.githubusercontent.com/web-platform-tests/wpt/{REV}/{folder}/{name}',timeout=30).read())
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(name)
        text = raw.decode()
        if name.endswith('.dat'):
            for part in re.split('^#data\n',text,flags=re.M)[1:]:
                data, meta = part.split('\n#errors\n',1)
                if '#script-' in meta or '#document-fragment' in meta:
                    continue
                groups['tree'].append((data,meta.split('#document\n',1)[1].rstrip('\n')))
        if name.endswith('.json'):
            for row in json.loads(text):
                if isinstance(row,dict):
                    groups['url'].append(([row['input'],row.get('base')],False if row.get('failure') else row['href']))
        if name.endswith('.html'):
            section = text.split('tests = [',1)[1].split('];',1)[0]
            for item in section.splitlines():
                match = re.match(r'\s*\[\s*("[^"]*")\s*,\s*("[^"]*")',item)
                if match and not re.search(r'var\(|currentcolor|inherit|cqw',item,re.I):
                    groups['color'].append(tuple(map(json.loads, match.groups())))
    # Separate integration checks. A grid cell is one CSS pixel.
    for width in (1,3,6):
        for height in (1,2):
            for color,hexcode in [('red','ff0000'),('#00f','0000ff'),('rgb(0, 255, 0)','00ff00')]:
                for tag in ['div','section']:
                    html = f'<{tag} style="background-color:{color};width:{width}px;height:{height}px"></{tag}>'
                    groups['paint'].append(([html,8,3],[[hexcode if x<width and y<height else 'ffffff' for x in range(8)] for y in range(3)]))
    return groups

RUN = """
import json, sys
sys.path.insert(0,'/engine')
solve = __import__(sys.argv[1]).solve
for line in sys.stdin:
    try:
        print(json.dumps(solve(json.loads(line)), allow_nan=False))
    except Exception:
        print('null')
"""

def run(module, rows, sources):
    if module not in MODULES:
        raise ValueError(module)
    name = 'tinywind-'+uuid.uuid4().hex
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryFile() as out:
        for k in MODULES:
            (Path(d)/(k+'.py')).write_text(sources[k])
            (Path(d)/(k+'.py')).chmod(0o444)
        Path(d).chmod(0o755)
        args = ['docker','run','--rm','--name',name,'-i','--network=none','--read-only',
                '--cap-drop=ALL','--security-opt=no-new-privileges','--user=65534:65534',
                '--pids-limit=12','--cpus=1','--memory=256m','--memory-swap=256m',
                '--log-driver=none','-v',d+':/engine:ro',IMAGE,'python','-IB','-c',RUN,module]
        data = ''.join(json.dumps(x)+'\n' for x,_ in rows).encode()
        try:
            proc = subprocess.run(args,input=data,stdout=out,stderr=subprocess.DEVNULL,timeout=18)
            if proc.returncode or out.tell()>8000000:
                raise ValueError('runtime')
            out.seek(0)
            answers = [json.loads(s) for s in out]
            if len(answers)!=len(rows):
                raise ValueError('line count')
        except subprocess.TimeoutExpired:
            subprocess.run(['docker','rm','-f',name],capture_output=True)
            raise ValueError('timeout')
    return {i for i,(_,y) in enumerate(rows) if type(answers[i]) is type(y) and answers[i]==y}, answers

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as cache:
        groups = vectors(Path(sys.argv[1] if len(sys.argv)>1 else cache))
        sources = {k:(HERE/(k+'.py')).read_text() for k in MODULES}
        for k, rows in groups.items():
            print(k,len(run(k,rows,sources)[0]),len(rows))
