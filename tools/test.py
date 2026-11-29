#!/usr/bin/env python3
"""Run the editor's browser tests in headless Chrome or Edge.

    python tools/test.py            # 1400x900 and 390x900
    CHROME=/path/to/chrome python tools/test.py

The test script (tests/editor.test.html) is appended to index.html in a temporary folder, the page runs it,
and the results are read back from the page. Each run starts with an empty browser profile.
"""
import html, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = [os.environ.get('CHROME'), shutil.which('google-chrome'), shutil.which('chromium'), shutil.which('chrome'),
              r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
              '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']


def main():
    browser = next((c for c in CANDIDATES if c and os.path.exists(c)), None)
    if not browser:
        sys.exit('No Chrome or Edge found. Set CHROME to its path.')
    tmp = tempfile.mkdtemp(prefix='pixel-me-test-')
    shutil.copytree(os.path.join(ROOT, 'fonts'), os.path.join(tmp, 'fonts'))
    page = os.path.join(tmp, 'test.html')
    with open(page, 'w', encoding='utf-8') as f:
        f.write(open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read())
        f.write(open(os.path.join(ROOT, 'tests', 'editor.test.html'), encoding='utf-8').read())
    failed = 0
    for size in ('1400,900', '390,900'):
        out = subprocess.run([browser, '--headless=new', '--disable-gpu', '--window-size=' + size, '--virtual-time-budget=10000',
                              '--user-data-dir=' + os.path.join(tmp, 'profile-' + size.replace(',', 'x')), '--dump-dom', 'file:///' + page.replace('\\', '/')],
                             capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
        m = re.search(r'<pre id="TEST">(.*?)</pre>', out, re.S)
        lines = html.unescape(m.group(1)).split('\n') if m else ['ERROR no result from the page']
        bad = [l for l in lines if not l.startswith('PASS')]
        failed += len(bad)
        print(f'{size}: {len(lines) - len(bad)} passed, {len(bad)} failed')
        for l in bad:
            print('  ' + l)
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
