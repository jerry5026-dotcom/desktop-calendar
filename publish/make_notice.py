# 새 버전 안내(update.json)를 만들고 서명합니다. 비밀 키는 SIGNING_KEY로만 받고, 기록에도 파일에도 남기지 않습니다.
import base64, hashlib, json, os, re, subprocess, sys, tempfile

def stop(why):
    # 깃허브에서는 실행 결과 화면에 바로 보이게 합니다.
    print(('::error::' if 'GITHUB_ACTIONS' in os.environ else '멈춤: ') + why)
    sys.exit(1)

folder = sys.argv[1]
try:
    exe = open(os.path.join(folder, 'DesktopCalendar.exe'), 'rb').read()
    text = open(os.path.join(folder, 'News.txt'), encoding='utf-8-sig').read()
except FileNotFoundError as e:
    stop(folder + ' 폴더에 ' + os.path.basename(e.filename) + ' 파일이 없습니다.')
except UnicodeDecodeError:
    stop('News.txt의 글자를 읽지 못했습니다. UTF-8로 저장한 파일을 넣어 주세요.')
top = re.search(r'(?m)^(\d+\.\d+\.\d+) (\d{4}\.\d{1,2}\.\d{1,2}\.)\s*$', text) or stop('News.txt 맨 위에서 버전과 날짜를 찾지 못했습니다.')
version, date = top[1], top[2]
news = '\n'.join(line.strip() for line in text[top.start():].splitlines() if line.strip())
order = [tuple(map(int, v.split('.'))) for v in re.findall(r'(?m)^(\d+\.\d+\.\d+) \d{4}\.\d{1,2}\.\d{1,2}\.\s*$', text)]
if len(order) > 1 and order[0] <= order[1]:
    stop('News.txt 맨 위의 버전(' + version + ')이 그 아래에 적힌 앞 버전보다 높지 않습니다.')

at = exe.rfind('FileVersion'.encode('utf-16le'))
if version.encode('utf-16le') not in exe[at:at + 64]:
    stop('프로그램의 버전이 News.txt 맨 위에 적힌 버전(' + version + ')과 다릅니다.')

key = os.environ.get('SIGNING_KEY', '').strip()
if 'PRIVATE KEY' not in key:
    stop('비밀 값 SIGNING_KEY가 없습니다. 저장소 설정에서 서명 키를 넣어 주세요.')
handle, path = tempfile.mkstemp()
try:
    os.write(handle, (key + '\n').encode()); os.close(handle)
    run = lambda *a, **k: subprocess.run(['openssl', *a], capture_output=True, **k)
    shown = run('rsa', '-in', path, '-noout', '-modulus', text=True)
    if shown.returncode:
        stop('SIGNING_KEY를 읽지 못했습니다. 처음부터 끝까지 그대로 붙여 넣었는지 확인해 주세요.')
    public = base64.b64encode(bytes.fromhex(shown.stdout.split('=')[1].strip())).decode()
    if public.encode('utf-16le') not in exe:
        stop('이 프로그램은 다른 서명 키로 만든 것입니다. 이대로 배포하면 받은 사람이 업데이트할 수 없습니다.')
    notice = dict(version=version, date=date, size=len(exe), sha256=hashlib.sha256(exe).hexdigest(), news=news)
    said = '\n'.join([version, date, str(len(exe)), notice['sha256'], news]).encode()
    notice['signature'] = base64.b64encode(run('dgst', '-sha256', '-sign', path, input=said, check=True).stdout).decode()
finally:
    os.remove(path)

data = json.dumps(notice, ensure_ascii=False, indent=2).encode()
if len(data) > 64 * 1024:
    stop('달라진 점이 너무 깁니다.')
open(os.path.join(folder, 'update.json'), 'wb').write(data)
items = re.split(r'(?m)^\d+\.\d+\.\d+ .*$', news)[1].strip()
open(os.path.join(folder, 'notes.md'), 'w', encoding='utf-8').write('`DesktopCalendar.exe`를 누르면 내려받습니다. 내려받거나 켤 때 막히면 [안내 페이지](https://github.com/jerry5026-dotcom/desktop-calendar#내려받거나-켤-때-막히면)의 ‘2. 설치 방법’을 누르세요.\n\n' + items + '\n')
if 'GITHUB_OUTPUT' in os.environ:
    open(os.environ['GITHUB_OUTPUT'], 'a').write('version=' + version + '\n')
print('준비됨', version, date, len(exe), '바이트')
