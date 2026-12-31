"""追加の効果音用に、演奏で使う録音だけを取得する。"""
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

REVISIONS = {
    'VCSL': '7f9e4b50cf48d03092cbcb8091c77bc67cd81409',
    'VSCO-2-CE': '52ceb8232052f43e60090dbdccc6eff7d0252ac2',
}


def fetch(dest, url):
    if not dest.is_file():
        dest.parent.mkdir(exist_ok=True, parents=True)
        with urlopen(url, timeout=60) as res:
            data = res.read()
        dest.write_bytes(data)


def instruments(root):
    def get(path):
        repo, name = path.split('/', 1)
        fetch(root / path, f'https://raw.githubusercontent.com/sgossner/{repo}/{REVISIONS[repo]}/{quote(name)}')

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(get, Path(__file__).with_name('extra-samples.txt').read_text().splitlines()))


if __name__ == '__main__':
    instruments(Path(sys.argv[1]))
