# 配布用の zip（dinput8.dll・説明書・フォントのライセンス）を作る
import os, zipfile
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

def main(out=os.path.join(HERE, 'dist', 'JadeEmpire_JP.zip')):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    files = [
        (os.path.join(HERE, 'dll', 'dinput8.dll'), 'dinput8.dll'),
        (os.path.join(HERE, 'dist_src', 'はじめにお読みください.txt'), 'はじめにお読みください.txt'),
        (os.path.join(HERE, 'dist_src', 'OFL.txt'), 'OFL.txt'),
    ]
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for src, name in files:
            z.write(src, name)
    print(out, os.path.getsize(out))

if __name__ == '__main__':
    main()
