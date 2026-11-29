"""OCR-guided VNC authoring within the calibrated fictional bank layout; no DOM access.

Each run captures fresh RPA Sandbox stages. Generated low-level replay scripts
pause for shuffled virtual keypads; this driver solves fresh demo keypads by OCR.
"""
import argparse
import base64
import json
import io
from tempfile import TemporaryDirectory
import os
from pathlib import Path
import re
import sys
import time

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO / 'integrations/rpa-mcp'), str(REPO / 'sample-rpa')]
from authoring import Authoring, engine
import vnc_profile


def normalized(text):
    return re.sub(r'\s+', ' ', text).strip().casefold()


class BankAgent:
    def __init__(self, port, directory, host='127.0.0.1'):
        os.environ['RPA_VNC_HOST'] = host
        os.environ['RPA_VNC_PORT'] = str(port)
        # Explicit demo targets take precedence over any saved workspace target.
        if 'RPA_SESSION_VNC_PASSWORD' in os.environ:
            os.environ['VNC_PASSWORD'] = os.environ['RPA_SESSION_VNC_PASSWORD']
        else:
            password = vnc_profile.load_password(host, port)
            if password is not None:
                os.environ['VNC_PASSWORD'] = password
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.author = Authoring()
        self.saved = []
        self.frame = None

    def call(self, tool_name, **args):
        if self.author.id:
            args.setdefault('session_id', self.author.id)
        result, image = self.author.call(tool_name, self.directory, args)
        if image:
            (self.directory / 'latest.png').write_bytes(base64.b64decode(image))
        return result

    def start(self, title, description, target_app='RPA Bank'):
        if self.author.session:
            self.stop()
        frame = self.call('rpa_read_screen', ocr=False, include_image=False)
        if (frame['width'], frame['height']) != (1920, 1080):
            raise RuntimeError('Set the VNC desktop to 1920x1080 before recording.')
        result = self.call('rpa_record_start', title=title, description=description,
                           target_app=target_app, browser=False,
                           preconditions=('1920x1080 desktop; 100% scaling and browser zoom; English demo UI; ' +
                                          ('Edge maximized with stable toolbar.' if target_app == 'Gildong Bank' else 'Edge F11 fullscreen.')))
        print(json.dumps({'stage': title, **result}), flush=True)
        return result

    def stop(self):
        if self.author.session:
            result = self.call('rpa_record_stop')
            self.saved.append(result)
            (self.directory / 'captured-stages.json').write_text(json.dumps(self.saved, indent=2))
            return result

    def screen(self, bbox=None, image=False):
        args = dict(languages=['en'], include_image=image)
        if bbox:
            args['bbox'] = bbox
        self.frame = self.call('rpa_record_screen', **args)
        if (self.frame['width'], self.frame['height']) != (1920, 1080):
            raise RuntimeError('Set the VNC desktop to 1920x1080 before recording.')
        return self.frame

    def input(self, action, **args):
        return self.call('rpa_record_input', action=action, **args)

    def click(self, x, y, delay=1.1):
        self.input('click', x=round(x), y=round(y))
        time.sleep(delay)

    def key(self, *keys):
        self.input('key', keys=list(keys))
        time.sleep(0.15)

    def text(self, value):
        self.input('text', text=value)

    def matches(self, label, frame=None, contains=False):
        frame = frame or self.screen()
        target = normalized(label)
        return [line for line in frame['lines'] if
                (target in normalized(line['text']) if contains else normalized(line['text']) == target)
                and line['confidence'] >= 0.65]

    def locate(self, label, *, contains=False, bbox=None, attempts=3):
        self.input('move', x=1600, y=900)
        time.sleep(0.2)
        for _ in range(attempts):
            frame = self.screen(bbox or [420, 0, 1080, 950])
            found = self.matches(label, frame, contains)
            if len(found) == 1:
                x1, y1, x2, y2 = found[0]['xyxy']
                bx, by = frame['bbox'][:2]
                return [x1+bx, y1+by, x2+bx, y2+by]
            time.sleep(0.5)
        raise RuntimeError(f'Visible control missing or ambiguous: {label}')

    def click_text(self, label, **kwargs):
        x1,y1,x2,y2 = self.locate(label, **kwargs)
        self.click((x1+x2)/2, (y1+y2)/2)

    def fill_below(self, label, value, offset=30, bbox=None):
        x1,y1,x2,y2 = self.locate(label, bbox=bbox)
        self.click(x1+100,y2+offset, delay=0.2)
        self.key(0xFFE3, ord('a'))
        self.text(value)

    def navigate(self, url):
        self.key(0xFFE3, ord('l'))
        time.sleep(0.6)
        self.text(url)
        time.sleep(0.4)
        self.key(0xFF0D)
        time.sleep(2)

    def checkpoint(self, label, name, contains=False, bbox=None):
        rect = self.locate(label, contains=contains, bbox=bbox)
        x1,y1,x2,y2 = rect
        bbox = [max(0,x1-12),max(0,y1-8),min(1919,x2+12)-max(0,x1-12),min(1079,y2+8)-max(0,y1-8)]
        frame = self.call('rpa_record_screen', ocr=False, include_image=False)
        result = self.call('rpa_record_save_region', frame_id=frame['frame_id'], bbox=bbox,
                          kind='ocr', name=name, expected_text=label, languages=['en'])
        print(json.dumps({'checkpoint':name,'expected':label}),flush=True)
        return result

    def demo_keypad(self, *, otp=False, submit, bbox=None):
        """Read only public synthetic codes shown by this demo, never real OTPs.

        Keypad taps are a protected credential block in exported recordings, so
        replay pauses for fresh input instead of reusing random coordinates.
        """
        self.input('move', x=1600, y=900)
        time.sleep(0.3)
        frame = self.screen(bbox or [690,180,550,800])
        digits = {}
        for row in frame['lines']:
            text = row['text'].strip()
            if re.fullmatch(r'[0-9]',text) and row['confidence'] >= 0.65:
                if text in digits:
                    raise RuntimeError('Ambiguous keypad digit; inspect the live screen.')
                digits[text] = row['xyxy']
        if len(digits) >= 7 and set(digits) != set('0123456789'):
            # Small isolated glyphs can evade text detection. Recover only missing
            # grid cells using enlarged image crops and the same RPA OCR engine.
            from PIL import Image
            def clusters(values):
                groups=[]
                for value in sorted(values):
                    if not groups or value-groups[-1][-1] > 20:
                        groups.append([value])
                    else: groups[-1].append(value)
                return [sum(g)/len(g) for g in groups]
            xs=clusters([(r[0]+r[2])/2 for r in digits.values()])
            ys=clusters([(r[1]+r[3])/2 for r in digits.values()])
            if len(xs)==3 and len(ys)==4:
                png=self.author.snapshot[2][0]
                with Image.open(io.BytesIO(png)) as source, TemporaryDirectory() as tmp:
                    for row,y in enumerate(ys):
                        for col,x in enumerate(xs):
                            if row==3 and col!=1: continue
                            if any(abs((r[0]+r[2])/2-x)<20 and abs((r[1]+r[3])/2-y)<20 for r in digits.values()): continue
                            bx,by=frame['bbox'][:2]
                            crop=source.crop((round(bx+x-25),round(by+y-19),round(bx+x+25),round(by+y+19))).resize((200,152))
                            path=Path(tmp)/'digit.png';crop.save(path)
                            candidates=engine.recognize(str(path),languages=('en',),allow_rec_fallback=True)
                            values={r['text'].strip() for r in candidates if re.fullmatch('[0-9]',r['text'].strip()) and r['confidence']>=.8}
                            if len(values)==1:
                                value=values.pop()
                                if value not in digits: digits[value]=[x-10,y-10,x+10,y+10]
        if set(digits) != set('0123456789'):
            raise RuntimeError('OCR did not identify all shuffled keypad digits; no input sent.')
        alltext='\n'.join(row['text'] for row in frame['lines'])
        if otp:
            codes = re.findall(r'(?<!\d)\d{6}(?!\d)',alltext)
            if len(codes) != 1:
                raise RuntimeError('Visible synthetic OTP is missing or ambiguous.')
            value = codes[0]
        else:
            codes = re.findall(r'(?<!\d)\d{4}(?!\d)', '\n'.join(row['text'] for row in frame['lines'] if 'pin' in row['text'].casefold()))
            if len(codes) != 1:
                raise RuntimeError('Visible synthetic PIN is missing or ambiguous.')
            value = codes[0]
        bx,by=frame['bbox'][:2]
        rec=self.author.session.toolbar.recorder
        points=[(bx+(r[0]+r[2])/2,by+(r[1]+r[3])/2) for r in digits.values()]
        left,top=map(int,(min(p[0] for p in points)-35,min(p[1] for p in points)-18))
        right,bottom=map(int,(max(p[0] for p in points)+35,max(p[1] for p in points)+18))
        rec.add_vkbd_region('demo_otp' if otp else 'demo_pin',left,top,right-left,bottom-top)
        rec.begin_credential('otp' if otp else 'pin','DEMO_OTP' if otp else 'DEMO_PIN','Public synthetic code on demo screen')
        try:
            for digit in value:
                x1,y1,x2,y2=digits[digit]
                self.author._send(rec,lambda x=round(bx+(x1+x2)/2),y=round(by+(y1+y2)/2):engine.mouse_click(x,y))
                time.sleep(0.15)
        finally:
            rec.end_credential()
        controls = self.matches(submit, frame)
        if len(controls) != 1:
            raise RuntimeError('Keypad submit button is missing or ambiguous; inspect before retrying.')
        x1,y1,x2,y2 = controls[0]['xyxy']
        self.click(bx+(x1+x2)/2, by+(y1+y2)/2)
        time.sleep(1)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=5901)
    parser.add_argument('--url',default='http://192.168.122.1:8765/?lang=en')
    parser.add_argument('--output',type=Path,default=Path(__file__).parent)
    parser.add_argument('--account-name',default='AI Expenses')
    parser.add_argument('--recipient',default='520-100-000121')
    args=parser.parse_args()
    a=BankAgent(args.port,args.output)
    try:
        a.start('RPA Bank | Certificate sign-in','Open the English bank and authenticate the seeded corporate demo customer with the displayed synthetic PIN.')
        a.navigate(args.url)
        a.click_text('Certificate sign-in',contains=True,bbox=[470,415,190,60])
        a.demo_keypad(submit='Sign in')
        a.checkpoint('Account overview','signed_in',bbox=[450,340,450,70])
        a.start('RPA Bank | Open expenses account','Open a zero-balance checking account named AI Expenses and verify the account-opened receipt.')
        a.click_text('Manage accounts',bbox=[1040,150,240,50])
        a.click_text('Open checking account',bbox=[450,250,600,300])
        a.fill_below('Account nickname',args.account_name,bbox=[710,510,230,40])
        a.click_text('Review new account',bbox=[710,590,200,65])
        a.click_text('Verify OTP')
        a.demo_keypad(otp=True,submit='Open account',bbox=[700,250,520,600])
        a.checkpoint('Account opened','account_opened',bbox=[700,420,520,100])
        a.click_text('Confirm',bbox=[710,555,110,55])
        a.start('RPA Bank | Pay demo invoice','Transfer KRW 25,000 to the seeded Gildong Bank account and verify the receipt; this stage changes fictional balances.')
        a.click_text('Transfer',bbox=[400,100,1120,220])
        x1,y1,x2,y2=a.locate('Receiving bank and account',bbox=[465,510,300,40])
        a.click(x1+80,y2+30)
        a.key(0xFF50)  # Home: RPA Bank.
        a.key(0xFF54)  # Down: Gildong Bank.
        a.key(0xFF0D)
        a.key(0xFF09)  # Recipient field follows receiving-bank selector.
        a.text(args.recipient)
        a.fill_below('Transfer amount (KRW)','25000',bbox=[465,650,300,40])
        a.fill_below('Memo (optional)','AI demo invoice',bbox=[465,740,300,35])
        a.click_text('Continue to review',bbox=[470,825,185,50])
        a.checkpoint('KRW 25,000','invoice_amount_review',bbox=[1040,525,175,50])
        a.click_text('Verify OTP')
        a.demo_keypad(otp=True,submit='Send transfer',bbox=[700,250,520,600])
        a.checkpoint('Transfer complete','invoice_paid',bbox=[705,400,200,50])
        a.click_text('View transactions',bbox=[855,620,170,50])
        a.checkpoint('Transaction history','payment_history',bbox=[470,308,400,45])
    finally:
        a.stop()

if __name__=='__main__':
    main()
