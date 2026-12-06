"""A personal, command-only ACP agent. No model, shell tools or chat history."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

START = re.compile(
    r"(?:rpa\s*(?:스크립트(?:는|를)?)?\s*)?내가\s*(?:직접|수동으로)?\s*"
    r"(?:rpa\s*스크립트(?:는|를)?\s*)?만들[게께](?:요)?[.!]?"
    r"|(?:웹\s*)?레코더\s*열어\s*줘[.!]?|녹화\s*시작[.!]?"
    r"|start recording[.!]?|i['’]ll (?:demonstrate|make it myself)[.!]?", re.I)
STOP = re.compile(r"(?:녹화\s*)?(?:중지|종료|끝|그만|다 했어)[.!]?|stop recording[.!]?", re.I)
HELP = '개인 VNC 화면을 연결하고 “내가 만들께”라고 보내세요. 녹화를 마치면 “녹화 중지”라고 보내세요. / Start recording · Stop recording'
GUIDE = ('녹화를 시작하고 호스트 브라우저에 열기 요청을 보냈습니다. 웹 레코더 안에서 웹페이지나 프로그램의 '
         '버튼을 누르고 입력하는 과정을 보여 주세요. RPA가 순서를 저장해 다음에 그대로 따라 합니다. '
         '비밀번호는 일반 입력으로 녹화하지 마세요. 끝나면 “녹화 중지”를 보내세요.')


def command(blocks):
    # OpenBot prepends context blocks. Never search instructions, quoted examples or files.
    if not blocks or any(b.get('type') != 'text' for b in blocks):
        return None
    for block in blocks[:-1]:
        text = block.get('text', '').strip()
        if not re.fullmatch(r'<(openbot-developer-instructions|openbot_(?:section_teammates|agent_context|'
                            r'saved_memories|saved_memories_update|agent_instructions|saved_logins|turn_style|'
                            r'reply_language|session_reload|stop))>\n.*\n</\1>', text, re.S):
            return None
    text = blocks[-1].get('text', '').strip()
    if START.fullmatch(text):
        return 'start'
    if STOP.fullmatch(text):
        return 'stop'
    return None


class Recorder:
    def __init__(self):
        self.process = None
        self.owner = self.recording = None
        self.counter = 0

    def call(self, name, arguments):
        if not self.process:
            home = Path.home() / '.local/share/rpa-sandbox'
            env = os.environ.copy()
            env['PYTHONIOENCODING'] = 'utf-8'
            root = Path(env.get('RPA_RECORDINGS_DIR') or home / 'recordings')
            if not root.is_absolute() or any(env.get(k) for k in
                    ('RPA_ISOLATED_ROOT', 'RPA_ISOLATED_WORKER', 'RPA_WORKSPACES')):
                raise ValueError('Personal workspace required')
            root.mkdir(parents=True, exist_ok=True, mode=0o700)
            env['RPA_RECORDINGS_DIR'] = str(root)
            entry = Path(__file__).resolve().parent / 'bundle/server/server.py'
            self.process = subprocess.Popen([sys.executable, '-B', str(entry)], env=env,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding='utf-8')
        self.counter += 1
        msg = dict(jsonrpc='2.0', id=self.counter, method='tools/call',
                   params=dict(name=name, arguments=arguments))
        print(json.dumps(msg), file=self.process.stdin, flush=True)
        response = json.loads(self.process.stdout.readline())
        if response.get('id') != self.counter:
            raise ValueError('Unexpected response')
        result = response['result']
        text = result['content'][0]['text']
        if result.get('isError'):
            if 'Start the configured VNC desktop' in text:
                raise ConnectionRefusedError()
            raise ValueError('Recorder unavailable')
        return json.loads(text)

    def handle(self, sid, action):
        if not action:
            return HELP
        if self.owner and sid != self.owner:
            return '다른 대화에서 녹화 중입니다. 해당 대화에서 먼저 중지하세요.'
        if action == 'stop':
            if not self.recording:
                return '이 대화에서 시작한 녹화가 없습니다.'
            result = self.call('rpa_record_stop', {'session_id': self.recording})
            self.owner = self.recording = None
            return ('녹화를 중지했습니다. 저장한 워크플로를 확인하세요.' if result.get('workflow')
                    else '녹화를 중지했습니다. 저장된 동작이 없습니다.')
        if self.recording:
            return '이 대화에서 이미 녹화를 시작했습니다. “녹화 중지”로 마무리하세요.'
        result = self.call('rpa_record_start', {'open_browser': True})
        self.recording = result['session_id']
        self.owner = sid
        if result.get('browser_open_requested') is not True:
            self.handle(sid, 'stop')
            return '브라우저를 열 수 없어 녹화를 중지했습니다. 호스트의 기본 브라우저를 확인하세요.'
        return GUIDE

    def close(self):
        if self.process:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                self.process.wait()
            self.process.stdout.close()


def emit(**fields):
    print(json.dumps(dict(jsonrpc='2.0', **fields), ensure_ascii=True), flush=True)


def main():
    sys.stdin.reconfigure(encoding='utf-8')
    recorder = Recorder()
    sessions = set()
    try:
        for line in sys.stdin:
            msg = json.loads(line)
            if 'id' not in msg:
                continue
            method, params = msg.get('method'), msg.get('params', {})
            sid = params.get('sessionId')
            if method == 'initialize':
                result = dict(protocolVersion=1, agentCapabilities={},
                              agentInfo=dict(name='rpa-recorder', title='RPA Recorder', version='1.0.0'))
            elif method == 'session/new':
                sid = str(uuid4())
                sessions.add(sid)
                result = dict(sessionId=sid)
            elif method == 'session/prompt' and sid in sessions:
                try:
                    answer = recorder.handle(sid, command(params.get('prompt', [])))
                except ConnectionRefusedError:
                    answer = '개인 VNC 작업 화면에 연결할 수 없습니다. 호스트와 포트를 확인한 뒤 다시 시도하세요.'
                except (ValueError, KeyError, OSError, IndexError, TypeError):
                    answer = '녹화 상태를 확인하지 못했습니다. 개인 작업 화면, 설치 환경과 기존 녹화 세션을 확인하세요.'
                emit(method='session/update', params=dict(sessionId=sid, update=dict(
                    sessionUpdate='agent_message_chunk', content=dict(type='text', text=answer))))
                result = dict(stopReason='end_turn')
            else:
                emit(id=msg['id'], error=dict(code=-32601, message='Unsupported method or session'))
                continue
            emit(id=msg['id'], result=result)
    finally:
        recorder.close()


if __name__ == '__main__':
    main()
